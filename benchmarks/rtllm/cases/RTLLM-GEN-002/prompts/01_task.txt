Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/adder_pipe_64bit.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

Implement a module of a 64-bit ripple carry adder, which includes several registers to enable the pipeline stages. The output result is available on the result port, and the o_en = 1 indicates the availability of the result.

Module name:  
    adder_pipe_64bit               
Input ports:
    clk: Clock input
    rst_n: Active low reset signal
    i_en: Enable signal for addition operation
    adda: 64-bit input operand A
    addb: 64-bit input operand B
   
Output ports:
    result: 65-bit output representing the sum of adda and addb.
    o_en: Output enable signal.   

Implementation:
The module includes several registers to enable the pipeline stages and synchronize the input enable signal (i_en). These registers are controlled by the clock (clk) and reset (rst_n) signals.
The sum values for each pipeline stage are calculated by adding the corresponding input operands and carry signals.
The output enable signal (o_en) is updated based on the pipeline stages and synchronized with the clock (clk) and reset (rst_n) signals.

Give me the complete code.
