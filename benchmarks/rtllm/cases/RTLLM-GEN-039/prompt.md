Please act as a professional verilog designer.

Implement a module for edge detection. There is a slowly changing 1-bit signal a. When "a" changes from 0 to 1, the indicating signal rise is 1. When "a" changes from 1 to 0, the falling edge of signal a is shown, the indicating signal down is 1. rise or down will be set to 1 on the next clock when the corresponding edge appears, and then return to 0 until the corresponding edge appears again.

Module name:  
    edge_detect      

Input ports:
    clk: Clock signal.
    rst_n: Reset signal (active low).
    a: Input signal.

Output ports:
    rise: Output signal indicating a rising edge.
    down: Output signal indicating a falling edge.
On each rising clock edge compare a with the previously sampled a. Pulse rise for one cycle on 0 to 1, down on 1 to 0, otherwise set both low. Asynchronous active-low rst_n clears both outputs and the previous sample to zero.

Use the following module interface:
module edge_detect(
	input clk,
	input rst_n,
	input a,
	
	output reg rise,
	output reg down
);
Return only the complete Verilog module, including the header and endmodule.
