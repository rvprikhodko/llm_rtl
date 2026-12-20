Уточнённый наблюдаемый контракт адаптации RTLLM. При неоднозначности исходного описания используй этот контракт.
Параметр NUM_DIV принимает чётные значения 2..32, значение по умолчанию 6. Асинхронный активный нулём rst_n очищает счётчик и clk_div. После снятия сброса clk_div переключается через каждые NUM_DIV/2 положительных фронтов.

Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/freq_divbyeven.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

Frequency divider that divides the input clock frequency by even numbers. This module generates a divided clock signal by toggling its output every specified number of input clock cycles.

Module name: 
    freq_divbyeven

Input ports:
    clk: Input clock signal that will be divided.
    rst_n: Active-low reset signal to initialize the module.

Output ports:
    clk_div: Divided clock output signal.

Implementation:
    The frequency divider uses a counter (`cnt`) to count the number of clock cycles. The `NUM_DIV` parameter specifies the division factor, which must be an even number and defaults to 6. With the 4-bit counter, the valid even values are from 2 to 32.
    - When the reset signal (`rst_n`) is low, the counter and the divided clock signal (`clk_div`) are initialized to zero.
    - On each positive edge of the input clock (`clk`), if the counter is less than `NUM_DIV / 2 - 1`, the counter increments without changing the divided clock output.
    - When the counter reaches the specified limit, it resets to zero and toggles the `clk_div` output signal, effectively dividing the frequency of the input clock by the even number specified by `NUM_DIV`.

Counter:
    - The counter is a 4-bit register (`cnt`) that tracks the number of clock cycles.

Give me the complete code.
