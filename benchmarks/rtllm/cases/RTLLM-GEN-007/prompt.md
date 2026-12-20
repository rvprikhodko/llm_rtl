Accumulate non-overlapping groups of four unsigned 8-bit data_in values accepted on rising clk edges with valid_in high. Preserve the running sum across gaps. Output the 10-bit sum with a one-cycle valid_out pulse on the fourth accepted edge or consistently one cycle later. Accept consecutive groups without losing samples. Active-low rst_n clears all state and outputs.

Use the following module interface:
module accu(
    input               clk         ,   
    input               rst_n       ,
    input       [7:0]   data_in     ,
    input               valid_in     ,
 
    output  reg         valid_out     ,
    output  reg [9:0]   data_out
);
Return only the complete Verilog module, including the header and endmodule.
