Implement a 4-bit MUX-based clock domain synchronizer. Register data_in and data_en on rising clk_a, clearing both on asynchronous active-low arstn. Pass the registered enable through two cascaded flip-flops on rising clk_b. On rising clk_b, capture the registered data into dataout when the second enable stage is high, otherwise hold it. Asynchronous active-low brstn clears both enable stages and dataout. Input data is stable while data_en is high for at least three clk_b cycles. Changes are at least ten clk_b cycles apart.

Use the following module interface:
module synchronizer(
	input 				clk_a	, 
	input 				clk_b	,   
	input 				arstn	,
	input				brstn   ,
	input		[3:0]	data_in	,
	input               data_en ,

	output reg  [3:0] 	dataout
);
Return only the complete Verilog module, including the header and endmodule.
