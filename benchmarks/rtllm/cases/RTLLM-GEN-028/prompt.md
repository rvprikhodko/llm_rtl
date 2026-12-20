Implement a Mealy detector for overlapping 10011. Sample IN only on rising CLK edges. Asynchronous active-high RST clears history and forces MATCH low. Outside reset MATCH is combinationally high iff the last four sampled bits are 1001 and current IN is 1. Before four samples MATCH is low. Check MATCH before each rising edge. Input 100110011 must give 000010001.

Use the following module interface:
module fsm(IN,MATCH,CLK,RST);

input IN,CLK,RST;
output reg MATCH;
Return only the complete Verilog module, including the header and endmodule.
