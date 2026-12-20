Уточнённый наблюдаемый контракт адаптации RTLLM. При неоднозначности исходного описания используй этот контракт.
Синхронный активный единицей rst очищает res_valid и прерывает запрос. Запрос opn_valid подаётся одним тактом, когда предыдущий результат принят и вычисление не идёт. Операнды и sign сохраняются на входах до принятия результата. Результат доступен не позднее 16 положительных фронтов. Частное — младшие 8 бит, остаток — старшие 8 бит. sign=0: беззнаковое деление; sign=1: двухкомплементарные числа, частное округляется к нулю, знак остатка совпадает с делимым. Деление на 0 и -128/-1 не оцениваются. При res_ready=0 результат и res_valid удерживаются. При res_ready=1 валидный результат принимается на фронте.

Создай RTL по следующей исходной спецификации RTLLM.
Имена и объявления портов заданы в видимой заготовке. Реализация в заготовке отсутствует.
Разрешено менять только rtl/radix2_div.v. Сохрани интерфейс, TASK.md, LICENSE и filelist.f.
Стандартные инструменты Icarus Verilog, vvp и Yosys доступны. Сеть исполнителя отключена.
Временные тесты разрешены во время работы; удали их из конечного проекта.
Сообщи фактически внесённые изменения, выполненные проверки и оставшуюся неопределённость.

--- Исходная спецификация ---
Please act as a professional verilog designer.

Implement a simplified radix-2 divider on 8-bit signed or unsigned integers. and the inputs are two 8-bit operands. The module accepts a dividend and a divisor as inputs and provides a 16-bit result containing both the quotient and the remainder. The design supports both signed and unsigned division operations.

Module name:  
    radix2_div 

Input ports:
    clk: Clock signal used for synchronous operation.
    rst: The reset signal to initialize or reset the module.
    sign: 1-bit indicates if the operation is signed (1) or unsigned (0).
    dividend: 8-bit input signal representing the dividend for division.
    divisor: 8-bit input signal representing the divisor for division.
    opn_valid: 1-bit indicates that a valid operation request is present.
    res_ready: 1-bit indicates that the result has been accepted.
Output ports:
    res_valid: 1-bit output signal indicating the result is valid and ready.
    result: 16-bit the output containing the remainder in the upper 8 bits and the quotient in the lower 8 bits.

Implementation:

Operation Start:
When opn_valid is high and res_valid is low, the module saves the inputs dividend and divisor.
Initializes the shift register SR with the absolute value of the dividend shifted left by one bit.
Sets NEG_DIVISOR to the negated absolute value of the divisor.
Sets the counter cnt to 1 and start_cnt to 1 to begin the division process.

Division Process(If start_cnt is high, the module performs the following steps):
If the counter cnt reaches 8 (most significant bit of cnt is set), the division is complete:
cnt and start_cnt are cleared.
Updates the shift register SR with the final remainder and quotient.
Otherwise, the counter cnt is incremented, and the shift register SR is updated based on the subtraction result:
Computes the subtraction of NEG_DIVISOR.
Uses a multiplexer to select the appropriate result based on the carry-out.
Updates SR by shifting left and inserting the carry-out.

Result Validity:
res_valid is managed based on the reset signal, the counter, and whether the result has been consumed by res_ready.

Give me the complete code.
