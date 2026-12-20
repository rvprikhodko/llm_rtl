Implement a combinational 32-bit ALU. Hex aluc codes: ADD 20, ADDU 21, SUB 22, SUBU 23, AND 24, OR 25, XOR 26, NOR 27, SLT 2A, SLTU 2B, SLL 00, SRL 02, SRA 03, SLLV 04, SRLV 06, SRAV 07, LUI 0F. Return low 32 bits of a+b or a-b. Bitwise logic. SLT signed and SLTU unsigned return 0 or 1 for a<b, flag equals that comparison and is zero otherwise. Shift b by full unsigned a for immediate shifts or a[4:0] for variable shifts. Fill with zeros except arithmetic right uses b[31], including shifts >=32. LUI={a[15:0],16'b0}. zero=(r==0), negative=r[31]. carry is unsigned carry for additions, unsigned a>=b for subtractions, else zero. Signed overflow only for ADD and SUB. For unknown codes r=0, zero=1, all other flags zero. No X/Z or latches.

Use the following module interface:
module alu(
    input [31:0] a,
    input [31:0] b,
    input [5:0] aluc,
    output [31:0] r,
    output zero,
    output carry,
    output negative,
    output overflow,
    output flag
    );
Return only the complete Verilog module, including the header and endmodule.
