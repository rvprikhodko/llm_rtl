Implement a dual-clock asynchronous FIFO using dual-port RAM, Gray pointers and two-stage synchronizers. Support WIDTH 4 or 8 and DEPTH 4,8,16. Simultaneous active-low resets wrstn and rrstn clear pointers, wfull=0 and rempty=1. Write wdata on positive wclk when winc and not wfull. On positive rclk when rinc and not rempty, update rdata with the oldest word. Ignore overflow and underflow. Block the next operation immediately upon reaching full or empty. Allow up to four local edges for deassertion after remote pointer changes. Preserve order across pointer wrap. Include any helper modules.

Use the following module interface:
module asyn_fifo#(
	parameter	WIDTH = 8,
	parameter 	DEPTH = 16
)(
	input 					wclk	, 
	input 					rclk	,   
	input 					wrstn	,
	input					rrstn	,
	input 					winc	,
	input 			 		rinc	,
	input 		[WIDTH-1:0]	wdata	,

	output wire				wfull	,
	output wire				rempty	,
	output wire [WIDTH-1:0]	rdata
);
Return only complete Verilog code, including all required modules and their headers.
