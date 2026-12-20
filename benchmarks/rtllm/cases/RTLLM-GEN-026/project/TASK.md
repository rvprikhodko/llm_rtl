Уточнённый наблюдаемый контракт адаптации RTLLM. При неоднозначности исходного описания используй этот контракт.
Асинхронный активный единицей reset устанавливает out=8'b00000001. На каждом положительном фронте без reset единица сдвигается к старшему разряду и после бита 7 возвращается к биту 0. В out всегда одна единица после сброса.

Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/ring_counter.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional Verilog designer.

Implement a module of an 8-bit ring counter for cyclic state sequences.

Module name:
ring_counter

Input ports:
        clk: Clock signal that drives the state transitions of the ring counter.
        reset: Reset signal to initialize the counter to its starting state.

Output ports:
        out [7:0]: 8-bit output representing the current state of the ring counter. Only one bit is set high at any time, and the set bit cycles through the 8-bit output.

Internal logic:
1. State Transition: The ring counter follows a cyclic pattern where exactly one bit is set to 1 in the output at any given time, and the 1 shifts to the next bit with each clock pulse.
   
2. Initialization: When the reset signal is high, the counter is initialized to its starting state, typically with the least significant bit (LSB) of out set to 1 (i.e., out = 8'b0000_0001).

3. Cycling Behavior: On each rising edge of the clock signal, the 1 shifts to the next bit in the sequence, and after reaching the most significant bit (MSB), it wraps around to the LSB, creating a cyclic sequence.

Reset Behavior: When reset is high, the ring counter is reset to its initial state (out = 8'b0000_0001).

Give me the complete code.
