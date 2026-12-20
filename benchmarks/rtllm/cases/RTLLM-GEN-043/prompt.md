Convert bytes to words. Active-low asynchronous rst_n clears outputs, saved byte and pending result. On each rising edge accept data_in only if valid_in. Pair consecutive accepted bytes across arbitrary gaps, first byte high. If the second arrives at Ek, issue the word at Ek+1 with valid_out high for one cycle. Otherwise hold data_out and clear valid_out. Accept new bytes on output cycles too.

Use the following module interface:
module width_8to16(
	input 				   clk 		,   
	input 				   rst_n		,
	input				      valid_in	,
	input	   [7:0]		   data_in	,
 
 	output	reg			valid_out,
	output   reg [15:0]	data_out
);
Return only the complete Verilog module, including the header and endmodule.
