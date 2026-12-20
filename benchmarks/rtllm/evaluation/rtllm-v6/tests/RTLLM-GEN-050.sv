`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg [7:0] freq=3;wire wave_out;always #5 clk=~clk;square_wave d(clk,freq,wave_out);integer i;reg exp=0;
initial begin #1;if(wave_out!==0)$fatal(1,"initial");for(i=1;i<=12;i=i+1)begin @(posedge clk);#1;if(i%3==0)exp=~exp;if(wave_out!==exp)$fatal(1,"freq3 edge %0d",i);end
@(negedge clk);freq=1;@(posedge clk);#1;exp=~exp;if(wave_out!==exp)$fatal(1,"freq1");$display("VAI_CONTRACT_OK");$finish;end
initial begin #200;$fatal(1,"watchdog");end
endmodule