
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0,rst_n=1,a=0;wire rise,down;reg previous;integer stream,k;
edge_detect dut(clk,rst_n,a,rise,down);
task clear_state;
 begin clk=0;rst_n=0;previous=0;#1;
  if({rise,down} !== 2'b00)$fatal(1,"edge reset");rst_n=1;#1;end
endtask
task input_step(input reg value);
 reg[1:0] expected;
 begin clk=0;a=value;#2;expected={value & ~previous,~value & previous};clk=1;#1;
  if({rise,down} !== expected)$fatal(1,"edge value=%b previous=%b got=%b expected=%b",value,previous,{rise,down},expected);
  previous=value;clk=0;#1;
 end
endtask
initial begin
 clear_state;
 for(stream=0;stream<1024;stream=stream+1)begin
  clear_state;for(k=9;k>=0;k=k-1)input_step((stream>>k)&1);
 end
$display("VAI_RTL_GROUP __TOKEN__ all_10bit_streams");
 clear_state;repeat(10)input_step(0);repeat(10)input_step(1);repeat(10)input_step(0);
$display("VAI_RTL_GROUP __TOKEN__ pulse_and_hold");
 input_step(1);rst_n=0;#1;if({rise,down} !== 2'b00)$fatal(1,"reset between edges");
 previous=0;rst_n=1;#1;input_step(1);input_step(1);input_step(0);
$display("VAI_RTL_GROUP __TOKEN__ async_reset");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
