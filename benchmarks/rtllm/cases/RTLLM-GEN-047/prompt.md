Implement a multiply-accumulate unit. Asynchronous active-high rst clears c. On each rising clk edge add the low 32 bits of a*b to c, wrapping modulo 2**32.

Use the following module interface:
module pe(
    input clk,
    input rst,
    input [31:0] a,
    input [31:0] b,

    output [31:0] c
);
Return only the complete Verilog module, including the header and endmodule.
