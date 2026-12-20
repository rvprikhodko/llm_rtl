# Инструкция для стенда

Порядок работ:

1. Проверка Docker и GPU.
2. Прокси, Harbor и Nexus.
3. Репозитории и данные.
4. Сборка образа.
5. Проверка GPU в контейнере.
6. Фильтрация датасета с iverilog.
7. Подбор `micro_batch_size`.
8. Подбор LR.
9. Основная серия.
10. Результаты.
11. Полный прогон всех моделей.

Разделы 7–9 описывают ручной запуск одной модели. Для долгого прогона всех четырёх моделей подряд используйте раздел 11.

Если обучение завершено, перейдите к [генерации и функциональной проверке на RTLLM](rtllm_stage3.md). Все 50 задач поставляются с проектом в [benchmarks/rtllm](../benchmarks/rtllm/README.md).

## 1. Проверка Docker и GPU

Убедитесь, что Docker Desktop запущен и контейнеры видят видеокарту:

```powershell
cd E:\llm_rtl
powershell -ExecutionPolicy Bypass -File scripts\env_check.ps1 -DockerGpuTest > env_report.txt
```

В разделе `Docker GPU test` отчёта должна быть таблица `nvidia-smi` с RTX 4070 Ti SUPER.

Запуски умеют продолжаться с последнего чекпойнта (раздел 9).

## 2. Прокси, Harbor и Nexus

Нужно настроить прокси

## 3. Репозитории и данные

```powershell
cd E:\
git clone https://github.com/rvprikhodko/llm_rtl.git
cd llm_rtl
mkdir dataset
curl.exe -L -o dataset\Resyn27k.json https://raw.githubusercontent.com/hkust-zhiyao/RTL-Coder/main/dataset/Resyn27k.json
(Get-FileHash dataset\Resyn27k.json -Algorithm SHA256).Hash
```

Ожидаемый SHA-256 датасета: `6F50E411A17E667520A6E6B6FEFEA59684B6CD469639483BF3440D557ACE82AE`.

## 4. Сборка образа

```powershell
docker compose build
docker compose run --rm llm cat /opt/requirements-train.lock.txt > requirements-train.lock.txt
```

Первая сборка занимает 30–60 минут: базовый образ CUDA и PyTorch весят несколько гигабайт, а CUDA-ядра Mamba
(`mamba-ssm`, `causal-conv1d`) компилируются из исходников. Ядра нужны для Mamba и Zamba2.
Если они не собрались, образ всё равно будет создан, но в журнале сборки появится строка `WARNING: mamba kernels failed to build`.
Проверить результат можно так (ответ `True True` означает, что ядра установлены):

```powershell
docker compose run --rm llm python -c "import importlib.util as u; print(bool(u.find_spec('mamba_ssm')), bool(u.find_spec('causal_conv1d')))"
```

Файл `requirements-train.lock.txt` содержит точные версии пакетов. Сохраните его вместе с результатами:
он нужен для раздела о воспроизводимости.

## 5. Проверка GPU в контейнере

```powershell
docker compose run --rm llm python -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0), torch.cuda.get_device_capability(0), torch.cuda.is_bf16_supported())"
```

Ожидается: `True`, `NVIDIA GeForce RTX 4070 Ti SUPER`, `(8, 9)`, `True`.

Можете скачать модель заранее (около 3 ГБ), чтобы первый запуск не ждал загрузки. Модели хранятся в томе Docker `hf-cache`
и не скачиваются повторно:

```powershell
docker compose run --rm llm python -c "from transformers import AutoModelForCausalLM, AutoTokenizer as T; n='EleutherAI/pythia-1.4b'; T.from_pretrained(n, revision='step143000'); AutoModelForCausalLM.from_pretrained(n, revision='step143000')"
```

## 6. Фильтрация датасета с iverilog

На стенде датасет необходимо
пересобрать с iverilog, и обучать модели следует только на этом результате:

```powershell
docker compose run --rm llm python scripts/analyze_dataset.py dataset/Resyn27k.json --out dataset/analysis --rtllm benchmarks/rtllm/cases --iverilog --workers 32
docker compose run --rm llm python scripts/filter_dataset.py dataset/Resyn27k.json --out dataset/filtered --rtllm benchmarks/rtllm/cases --iverilog --workers 32
```

Без iverilog осталось 23 366 записей. С проверкой их станет меньше на число некомпилирующихся эталонов.
Сохраните `dataset/analysis/report.json` и `dataset/filtered/filter_report.json`: эти цифры войдут в сравнительный анализ.

## 7. Подбор micro_batch_size

Скрипт обучает по 3 шага на самых длинных примерах, поэтому измеренная пиковая память — оценка сверху:

```powershell
docker compose run --rm llm python scripts/probe_microbatch.py --config configs/train/pythia-1.4b.json --output runs/probe/pythia-1.4b
```

Впишите рекомендованное значение в `configs/train/pythia-1.4b.json` (`micro_batch_size`).
Значение `global_batch_size` менять не нужно: от него зависит число шагов, и оно одинаково для всех архитектур.
Перед запуском проверьте `nvidia-smi`: если видеокарта уже занята другими задачами, лучше подождать.

## 8. Подбор LR

```powershell
docker compose run -d --name lr-pythia llm python scripts/lr_search.py --config configs/train/pythia-1.4b.json --output runs/lr_search/pythia-1.4b
docker logs -f lr-pythia
```

Сетка: `5e-5, 1e-4, 2e-4, 5e-4, 1e-3, 2e-3, 5e-3`, одинаковая для всех архитектур. Каждое значение обучается на 20% данных
в течение 1 эпохи (около 7 минут), весь поиск занимает около 50 минут. Расходящиеся запуски помечаются как `diverged` и в выборе не участвуют.

Повторный запуск той же команды в той же папке обучает только недостающие значения. Перед ним удалите старый контейнер (`docker rm lr-pythia`).
Если лучший LR оказался на краю сетки (`best_on_grid_edge`), передайте расширенную сетку целиком через `--lrs`,
например `--lrs 5e-5 1e-4 2e-4 5e-4 1e-3 2e-3 5e-3 1e-2`.

Вписывать LR в конфиг не нужно: основная серия берёт его из `lr_search.json` (раздел 9).

## 9. Основная серия: 5 сидов

Каждая модель обучается 3 эпохи. Чекпойнты сохраняются через каждую четверть эпохи (`save_every_epoch_fraction: 0.25`,
12 срезов за запуск), а также каждые 30 минут чистого GPU-времени (`save_every_gpu_seconds: 1800`).

- **Срезы по эпохам** задаются шагами оптимизатора, поэтому у всех архитектур они соответствуют одним и тем же примерам.
  По ним сравниваются архитектуры при равном объёме данных и строятся кривые обучения.
- **Срезы по GPU-времени** используются для сравнения при равных GPU-часах.

Для каждого чекпойнта в `checkpoints/index.jsonl` записываются эпоха, шаг, токены, GPU-секунды и loss на валидации.

Флаг `--lr-from` берёт лучший LR из результатов подбора и записывает источник в `run_manifest.json`.
Если лучший LR оказался на краю сетки, обучение не запустится: сначала расширьте сетку (раздел 8).

Если в `runs\main\pythia-1.4b` уже лежит серия с другим LR, переименуйте её, чтобы сохранить для сравнения:

```powershell
Rename-Item runs\main\pythia-1.4b pythia-1.4b-lr2e-4
```

Запуск серии:

```powershell
docker compose run -d --name main-pythia llm bash -c "for s in 0 1 2 3 4; do python scripts/train_lora.py --config configs/train/pythia-1.4b.json --lr-from runs/lr_search/pythia-1.4b/lr_search.json --seed `$s --output runs/main/pythia-1.4b/s`$s || exit 1; done"
docker logs -f main-pythia
```

Если запуск прервался, продолжите его с последнего чекпойнта (пример для сида 3):

```powershell
docker rm main-pythia
docker compose run -d --name resume-s3 llm python scripts/train_lora.py --config configs/train/pythia-1.4b.json --lr-from runs/lr_search/pythia-1.4b/lr_search.json --seed 3 --output runs/main/pythia-1.4b/s3 --resume
```

После этого запустите оставшиеся сиды той же командой, что и серию, перечислив в цикле только их.
Время по первой серии: около 1.6 GPU-часа на сид (3 эпохи), то есть около 8–9 часов на серию из 5 сидов.
Если какой-то сид шёл заметно дольше остальных, скорее всего, на видеокарте работала чужая задача: проверьте `gpu_monitor.csv` в папке запуска.

## 10. Результаты

Все результаты сразу сохраняются в `E:\llm_rtl\runs`

## 11. Полный прогон всех моделей

Скрипт `scripts/run_all.py` последовательно обучает четыре модели: Pythia-1.4B, Mamba-1.4B, RWKV-4-1.5B и Zamba2-1.2B.
Конфиги лежат в `configs/train/`. Число обучаемых параметров LoRA у всех моделей около 12.6M, ранг подбирается автоматически.

Скрипт выполняет этапы по очереди, и каждый этап сначала проходят все модели:

1. **Подбор `micro_batch_size`** — около 5 минут на модель. Если модель не может обучаться (не собрались ядра Mamba,
   не загрузилось ядро RWKV, не хватает памяти), это выяснится в первые 20–30 минут прогона.
2. **Подбор LR** по общей сетке — около 50 минут на модель. Если лучший LR оказался на краю сетки, сетка расширяется
   автоматически (до двух раз).
3. **Основная серия** — 5 сидов по 3 эпохи. LR берётся из результатов подбора.

Если одна модель завершилась с ошибкой, она пропускается на следующих этапах, а остальные продолжают обучаться.

Перед запуском переименуйте серию Pythia, обученную с LR 2e-4: скрипт откажется продолжать серию с другим LR,
чем найден при подборе.

```powershell
Rename-Item runs\main\pythia-1.4b pythia-1.4b-lr2e-4
docker compose run -d --name run-all llm python scripts/run_all.py
docker logs -f run-all
```

Ориентировочное время — 1.5–2 суток, из них около 35 часов уходит на основные серии.

Состояние прогона:

- **`runs\run_all\status.json`** — что готово (`done`), что идёт (`running`), что завершилось с ошибкой (`failed`) и почему.
- **`runs\run_all\logs\`** — полный вывод каждого шага, например `mamba-1.4b-probe.log` или `rwkv-4-1.5b-s2.log`.

Если прогон прервался (перезапуск Docker Desktop, `wsl --shutdown`), удалите контейнер и запустите ту же команду ещё раз.
Готовые этапы будут пропущены, прерванное обучение продолжится с последнего чекпойнта:

```powershell
docker rm run-all
docker compose run -d --name run-all llm python scripts/run_all.py
```

Если нужно обучить только часть моделей или повторить отдельный этап, укажите их явно, например:

```powershell
docker compose run -d --name run-mamba llm python scripts/run_all.py --configs configs/train/mamba-1.4b.json --stages probe lr
```
