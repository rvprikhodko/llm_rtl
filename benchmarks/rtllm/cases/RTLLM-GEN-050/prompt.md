Implement a square wave generator. Initialize 8-bit count and wave_out to zero. On each rising edge if count==freq-1 clear count and toggle wave_out. Otherwise increment count modulo 256. Apply this rule even when freq changes. Valid freq is 1..255.

Use the following module interface:
module square_wave(
    input clk,                     
    input [7:0] freq,           
    output reg wave_out          
);
Return only the complete Verilog module, including the header and endmodule.
