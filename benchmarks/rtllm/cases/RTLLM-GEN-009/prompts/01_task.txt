Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/adder_32bit.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

Implement a module of a carry-lookahead 32-bit adder that uses the Carry-Lookahead Adder (CLA) architecture.

Module name:  
    adder_32bit               
Input ports:
    A[32:1]: 32-bit input operand A.
    B[32:1]: 32-bit input operand B.
Output ports:
    S[32:1]: 32-bit output representing the sum of A and B.
    C32: Carry-out output.

Implementation:
The top module adder_32bit consists of several instances of the 16 bit CLA block you design.

Give me the complete code.
