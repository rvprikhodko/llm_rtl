Implement a synthesizable signed two's complement 8x8 multiplier. Any algorithm including * is allowed. Asynchronous active-high reset cancels work and clears p and rdy. Capture a and b only on the first rising edge E0 after reset release. Keep p and rdy zero through E3. At E4 output the full 16-bit product and assert rdy. Hold both until reset.

Use the following module interface:
module multi_booth_8bit (p, rdy, clk, reset, a, b);

   input clk, reset;
   input [7:0] a, b;
   output [15:0] p;
   output rdy;
Return only the complete Verilog module, including the header and endmodule.
