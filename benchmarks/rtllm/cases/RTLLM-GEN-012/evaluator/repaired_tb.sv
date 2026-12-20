
`timescale 1ns/1ps
module benchmark_tb;

reg [3:0] A,B; wire A_greater,A_equal,A_less;
reg [2:0] expected; integer i,j;
comparator_4bit dut(A,B,A_greater,A_equal,A_less);
initial begin
 A=0;B=0;#1;
 for(i=0;i<16;i=i+1) for(j=0;j<16;j=j+1) begin
  A=i;B=j;expected[2]=(i>j);expected[1]=(i==j);expected[0]=(i<j);#1;
  if({A_greater,A_equal,A_less} !== expected)
   $fatal(1,"compare A=%0d B=%0d actual=%b expected=%b",i,j,{A_greater,A_equal,A_less},expected);
 end
 $display("VAI_RTL_GROUP __TOKEN__ all_pairs");$display("VAI_RTL_GROUP __TOKEN__ exclusive_known_outputs");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
