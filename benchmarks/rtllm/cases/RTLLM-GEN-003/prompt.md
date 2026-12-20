Implement an 8-word RAM with 6-bit words and 8-bit addresses. Active-low asynchronous rst_n clears all words and read_data and overrides all operations. On each rising edge of clk write write_data if write_en and write_addr is 0..7, otherwise ignore the write. Independently register the old word at read_addr if read_en and read_addr is 0..7, else register zero. Read before write on collisions. Hold between edges except reset.

Use the following module interface:
module RAM (
	input clk,
	input rst_n,
	
	input write_en,
	input [7:0]write_addr,
	input [5:0]write_data,
	
	input read_en,
	input [7:0]read_addr,
	output reg [5:0]read_data
);
Return only the complete Verilog module, including the header and endmodule.
