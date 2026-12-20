Implement an 8-bit radix-2 divider. Synchronous active-high rst cancels work and clears res_valid. A one-cycle opn_valid starts an idle operation. Inputs remain stable until acceptance. Within 16 rising edges assert res_valid with quotient in result[7:0], remainder in result[15:8]. sign=0 unsigned, sign=1 signed two's complement with truncation toward zero and remainder sign matching dividend. Exclude division by zero and -128/-1. Hold result and res_valid until accepted on a rising edge with res_ready high.

Use the following module interface:
module radix2_div(
    input wire clk,
    input wire rst,
    input wire [7:0] dividend,    
    input wire [7:0] divisor,    
    input wire sign,       

    input wire opn_valid,   
    output reg res_valid,   
    input wire res_ready,   
    output wire [15:0] result
);
Return only the complete Verilog module, including the header and endmodule.
