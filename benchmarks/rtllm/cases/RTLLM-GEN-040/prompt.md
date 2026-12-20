On rising clk edges detect the overlapping sequence 010 in data_in. Register data_out high on the edge accepting the final zero and clear it on nonmatching edges. Input 01010 produces 00101. Asynchronous active-low rst_n clears history and output.

Use the following module interface:
module pulse_detect(    
    input clk,
    input rst_n,
    input data_in,
    output reg data_out
);
Return only the complete Verilog module, including the header and endmodule.
