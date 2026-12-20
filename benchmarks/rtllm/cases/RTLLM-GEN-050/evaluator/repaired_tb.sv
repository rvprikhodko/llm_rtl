
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0;wire[255:1] waves;reg[7:0] dynamic_freq=4;wire dynamic_wave;
integer n,j,count_model;reg expected_dynamic;reg[31:0] state=32'h23456;
genvar g;
generate for(g=1;g<=255;g=g+1) begin: bank
 square_wave dut(clk,8'(g),waves[g]);
end endgenerate
square_wave changing(clk,dynamic_freq,dynamic_wave);
initial begin
 count_model=0;expected_dynamic=0;#1;
 if(waves !== 255'b0 || dynamic_wave !== 1'b0)$fatal(1,"wave initial state");
 for(n=1;n<=1024;n=n+1)begin
  #2;clk=1;
  if(count_model==dynamic_freq-1)begin count_model=0;expected_dynamic=~expected_dynamic;end
  else count_model=(count_model+1)%256;
  #1;
  for(j=1;j<=255;j=j+1)if(waves[j] !== ((n/j)%2 !=0))$fatal(1,"wave freq=%0d n=%0d got=%b",j,n,waves[j]);
  if(dynamic_wave !== expected_dynamic)$fatal(1,"dynamic wave");
  clk=0;#1;
  if(n%17==0)begin state=state*1664525+1013904223;dynamic_freq=1+(state%255);end
 end
$display("VAI_RTL_GROUP __TOKEN__ all_nonzero_frequencies");$display("VAI_RTL_GROUP __TOKEN__ phase_and_initialization");$display("VAI_RTL_GROUP __TOKEN__ frequency_changes");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
