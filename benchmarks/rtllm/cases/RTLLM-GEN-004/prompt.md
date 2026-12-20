Sample one bit on each rising edge. Pulse sequence_detected for one cycle after the last bit of 1001. Allow overlaps (1001001 matches at bits 4 and 7). Active-low asynchronous rst_n clears the history and output.

Use the following module interface:
module sequence_detector(
     input  clk, 
     input  rst_n,
     input  data_in, 
     output sequence_detected				
     );
Return only the complete Verilog module, including the header and endmodule.
