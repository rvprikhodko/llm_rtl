Convert four parallel bits to serial data, MSB first. Reset with active-low rst_n. On the first rising edge of each four-cycle frame latch d, pulse valid_out for one cycle and output d[3]. During the next three cycles output the remaining captured bits in order regardless of changes to d. Repeat with a new frame every four cycles.

Use the following module interface:
module parallel2serial(
	input wire clk  ,
	input wire rst_n  ,
	input wire [3:0]d ,
	output wire valid_out ,
	output wire dout
	);
Return only the complete Verilog module, including the header and endmodule.
