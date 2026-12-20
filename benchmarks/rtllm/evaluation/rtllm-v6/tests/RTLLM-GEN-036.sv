`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;wire clk_div;integer i,level=0,length=0,started=0,armed=0,cycles=0,last_rise=-1;
freq_divbyfrac dut(rst_n,clk,clk_div);
initial begin #1;rst_n=0;#1;if(clk_div!==0)$fatal(1,"FRAC async reset");rst_n=1;
for(i=0;i<180;i=i+1)begin #4;clk=~clk;#1;if(clk_div!==0&&clk_div!==1)$fatal(1,"FRAC unknown");
if(!started)begin if(!clk_div)armed=1;if(clk_div && armed)begin started=1;level=1;length=1;last_rise=i;end end
else if(clk_div==level)length=length+1;
else begin if((level==1 && length!=3)||(level==0 && length!=4))$fatal(1,"FRAC half steps level=%0d len=%0d",level,length);
if(clk_div)begin if(i-last_rise!=7)$fatal(1,"FRAC period");last_rise=i;cycles=cycles+1;end level=clk_div;length=1;end end
if(cycles<20)$fatal(1,"FRAC no waveform");#1;rst_n=0;#1;if(clk_div!==0)$fatal(1,"FRAC async reset running");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
