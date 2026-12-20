Capture din_serial on rising edges with din_valid high, MSB first. Retain the partial word during gaps. On the cycle after the eighth accepted bit, issue dout_parallel and pulse dout_valid for one cycle. Ignore any input on that output cycle. Asynchronous active-low rst_n clears the partial word, outputs and counter.

Use the following module interface:
module serial2parallel(
	input clk,
	input rst_n,
	input din_serial,
	input din_valid,
	output reg [7:0]dout_parallel,
	output reg dout_valid
);
Return only the complete Verilog module, including the header and endmodule.
