Уточнённый наблюдаемый контракт адаптации RTLLM. При неоднозначности исходного описания используй этот контракт.
Начальные count=0 и wave_out=0. freq допустим от 1 до 255; значение 0 не оценивается. На каждом положительном фронте при count==freq-1 обнули count и инвертируй wave_out. Иначе увеличь 8-битный count по модулю 256. Правило действует также при изменении freq между фронтами.

Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/square_wave.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

The module is a simple yet effective generator designed to produce square wave signals with variable frequency. It takes an input clock signal and a frequency value, and outputs a square wave signal toggling at the specified frequency.

Module name:  
    square_wave 
                 
Input ports:
    clk: Clock signal that drives the module.
    [7:0]freq: Frequency control, specifying how often the square wave toggles.

Output ports:
    wave_out: Square wave output signal.

Internal Registers:
    count (reg [7:0]): Counter register used to track cycles between wave toggles.
    
Implementation:
Counter Operation:
    The count register increments on each rising edge of the clk.
    When count reaches (freq - 1), the count is reset to 0 and wave_out is toggled (i.e., flipped from 0 to 1 or from 1 to 0).
    If count has not reached freq, it simply increments by one on the next clock cycle.
Square Wave Generation:
    The module produces a square wave by flipping the wave_out signal at the rate determined by freq.
    The higher the freq value, the slower the square wave toggles (i.e., the lower the output frequency), and vice versa.
    
Give me the complete code.
