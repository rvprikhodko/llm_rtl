Implement a four-word, four-bit LIFO stack. On rising Clk do nothing when EN=0, even during reset. When EN=1, Rst=1 clears the stack. Otherwise RW=0 pushes dataIn unless full and RW=1 pops the most recent word to dataOut unless empty. Update EMPTY and FULL to reflect the state after each operation.

Use the following module interface:
module LIFObuffer (
    input [3:0] dataIn,
    input RW,
    input EN,
    input Rst,
    input Clk,
    output reg EMPTY,
    output reg FULL,
    output reg [3:0] dataOut
);
Return only the complete Verilog module, including the header and endmodule.
