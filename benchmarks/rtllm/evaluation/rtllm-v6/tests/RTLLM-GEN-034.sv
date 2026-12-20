`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg RST=0;wire CLK_50,CLK_10,CLK_1;integer i;reg e50=0,e10=0,e1=0;integer c10=0,c100=0;
freq_div dut(.CLK_in(clk),.RST(RST),.CLK_50(CLK_50),.CLK_10(CLK_10),.CLK_1(CLK_1));
initial begin RST=1;#1;if({CLK_50,CLK_10,CLK_1}!==0)$fatal(1,"reset levels");RST=0;for(i=1;i<=1000;i=i+1)begin #5;clk=1;e50=~e50;if(c10==4)begin e10=~e10;c10=0;end else c10=c10+1;if(c100==49)begin e1=~e1;c100=0;end else c100=c100+1;#1;if({CLK_50,CLK_10,CLK_1}!=={e50,e10,e1})$fatal(1,"divider mismatch at %0d",i);#4;clk=0;end $display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
