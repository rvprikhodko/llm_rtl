
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0,reset=0;wire[7:0] out;integer n,round;reg[7:0] expected;
ring_counter dut(clk,reset,out);
task clear_state;
 begin clk=0;reset=1;expected=1;#1;if(out !== 8'h01)$fatal(1,"ring reset");reset=0;#1;end
endtask
task tick;
 begin #2;clk=1;expected={expected[6:0],expected[7]};#1;
  if(out !== expected)$fatal(1,"ring got=%b expected=%b",out,expected);clk=0;#1;end
endtask
initial begin
 clear_state;for(n=0;n<80;n=n+1)tick;
$display("VAI_RTL_GROUP __TOKEN__ ten_rotations");
 for(round=0;round<8;round=round+1)begin clear_state;for(n=0;n<round;n=n+1)tick;reset=1;#1;
  if(out !== 8'h01)$fatal(1,"ring async mid reset");reset=0;expected=1;#1;tick;end
$display("VAI_RTL_GROUP __TOKEN__ reset_every_phase");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
