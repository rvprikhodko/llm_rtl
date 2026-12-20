
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0,rst_n=1,data_in=0;wire sequence_detected;
integer stream,k;reg[3:0] history;integer received;
sequence_detector dut(clk,rst_n,data_in,sequence_detected);
task clear_history;
 begin clk=0;rst_n=0;history=0;received=0;#1;
  if(sequence_detected !== 1'b0)$fatal(1,"async reset");rst_n=1;#1;end
endtask
task bit_step(input reg bit_value);
 reg expected;
 begin clk=0;data_in=bit_value;#2;history={history[2:0],bit_value};received=received+1;
  expected=(received>=4 && history==4'b1001);clk=1;#1;
  if(sequence_detected !== expected)$fatal(1,"sequence history=%b count=%0d got=%b expected=%b",history,received,sequence_detected,expected);
  clk=0;#1;
 end
endtask
initial begin
 clear_history;
 for(stream=0;stream<4096;stream=stream+1) begin
  clear_history;
  for(k=11;k>=0;k=k-1)bit_step((stream>>k)&1);
 end
$display("VAI_RTL_GROUP __TOKEN__ all_12bit_streams");
 clear_history;
 bit_step(1);bit_step(0);bit_step(0);bit_step(1);bit_step(0);bit_step(0);bit_step(1);
$display("VAI_RTL_GROUP __TOKEN__ overlap_and_pulse");
 for(k=0;k<4;k=k+1)begin clear_history;bit_step(1);if(k>0)bit_step(0);if(k>1)bit_step(0);clear_history;bit_step(0);bit_step(0);bit_step(1);end
$display("VAI_RTL_GROUP __TOKEN__ reset_partial_match");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
