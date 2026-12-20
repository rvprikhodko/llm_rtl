Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/adder_16bit.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

Implement a module of a 16-bit full adder in combinational logic.

Module name:  
    adder_16bit               
Input ports:
    a[15:0]: 16-bit input operand A.
    b[15:0]: 16-bit input operand B.
    Cin: Carry-in input.
Output ports:
    y[15:0]: 16-bit output representing the sum of A and B.
    Co: Carry-out output.

Implementation:
In the adder_16bit module, you need to design a small bit-width adder(8-bit adder), which will be instantiated multiple times.

Give me the complete code.
