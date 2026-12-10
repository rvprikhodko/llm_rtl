# Проверка CUDA-ядер на стенде

В прогоне от 14 ноября у Mamba-1.4B и Zamba2-1.2B скрипт не обнаружил `mamba_ssm` и `causal_conv1d`. У RWKV-4-1.5B не загрузилось ядро `kernels-community/rwkv`. Все три модели остановились на этапе `probe`.

## 1. Проверка CUDA и версии пакетов

```powershell
docker compose run --rm llm python -c "import torch, transformers; print('PyTorch:', torch.__version__, 'CUDA:', torch.version.cuda, 'Transformers:', transformers.__version__); assert torch.cuda.is_available(), 'CUDA unavailable'; print(torch.cuda.get_device_name(0), 'bf16:', torch.cuda.is_bf16_supported())"
```

На стенде ожидается RTX 4070 Ti SUPER и `bf16: True`.

## 2. Проверка ядер Mamba и Zamba2

```powershell
docker compose run --rm llm python -c "import torch, mamba_ssm, causal_conv1d; from mamba_ssm.ops.selective_scan_interface import mamba_inner_fn; from mamba_ssm.ops.triton.ssd_combined import mamba_split_conv1d_scan_combined; from causal_conv1d import causal_conv1d_fn; print('Mamba and Zamba2 imports OK')"
```

Если импорт завершился ошибкой, то нужно пересоберпьб образ и переслать мне полный журнал установки.
```powershell
$env:INSTALL_MAMBA = '1'
New-Item -ItemType Directory -Force runs/alternatives | Out-Null
docker compose --progress plain build --no-cache llm 2>&1 |
    Tee-Object -FilePath runs/alternatives/build-kernels.log
docker compose run --rm llm bash -lc 'if test -f /opt/mamba-kernels-failed; then cat /opt/mamba-kernels-failed; exit 1; fi'
```

Если установка снова завершилась ошибкой, нужно сохранить `build-kernels.log` и traceback импорта и переслать мне.

## 3. Проверка загрузки ядра RWKV

```powershell
docker compose run --rm llm python -c "import torch; from kernels import get_kernel; k = get_kernel('kernels-community/rwkv', version=1); assert callable(k.forward_bf16) and callable(k.backward_bf16); print('RWKV kernel loaded')"
```

Если загрузка завершилась ошибкой, нужно сохранить traceback и переслать мне.

Готовое ядро RWKV имеет предел `Tmax=1024`. Для контекста 2048 обновлённый `train_lora.py` автоматически собирает ядро через `scripts/rwkv_cuda.py` с `Tmax=2048`. Исходники закреплены на конкретном коммите. При первом запуске нужны доступ к `raw.githubusercontent.com` и CUDA Toolkit с компилятором `nvcc`, который уже есть в образе `devel`. Исходники и готовая сборка сохраняются в томе `hf-cache` и используются при следующих запусках. Одного изменения Python-параметра `context_length` для готового ядра недостаточно.

## 4. Повтор пробы и запуск обучения

Успешный импорт подтверждает доступность пакетов. Этап `probe` проверяет шаг обучения на GPU и подбирает `micro_batch_size`. Нужно оставить `require_fast_kernels=true`, чтобы основная серия использовала быструю реализацию.

Нужно также указать каталог без предыдущих неудачных проб. Для подбора LR и обучения используйте тот же каталог, что и для успешной пробы.

```powershell
$runDir = 'runs/alternatives'
$modelConfigs = @(
    'configs/train/mamba-1.4b.json'
    'configs/train/rwkv-4-1.5b.json'
    'configs/train/zamba2-1.2b.json'
)

docker compose run --rm llm python scripts/run_all.py --runs-dir $runDir --stages probe --configs @modelConfigs
Get-Content "$runDir/run_all/status.json"
```

Если у каждой модели в `status.json` для этапа `probe` указано `done`, запустите подбор LR и основную серию:

```powershell
docker compose run -d --name run-alternatives llm python scripts/run_all.py --runs-dir $runDir --stages lr main --configs @modelConfigs
docker logs -f run-alternatives
```

Если проба завершилась ошибкой, перешлите `<каталог запуска>/probe/<модель>/probe.json` и `<каталог запуска>/run_all/logs/<модель>-probe.log`.
