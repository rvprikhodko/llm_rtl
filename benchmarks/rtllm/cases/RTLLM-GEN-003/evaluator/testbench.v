`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,we=0,re=0;reg[7:0]wa=0,ra=0;reg[5:0]wd=0;wire[5:0]rd;
reg[5:0]model[0:7],expected=0;integer i,j,k;reg[31:0]rng=32'hab039127;
RAM dut(clk,rst_n,we,wa,wd,re,ra,rd);
task step;begin if(re && ra<8)expected=model[ra];else expected=0;
if(we && wa<8)model[wa]=wd;#3;clk=1;#1;if(rd!==expected)$fatal(1,"RAM addr=%0d got=%h expected=%h",ra,rd,expected);#3;clk=0;#1;end endtask
task reset;begin rst_n=0;#1;if(rd!==0)$fatal(1,"RAM asynchronous reset");for(k=0;k<8;k=k+1)model[k]=0;#1;rst_n=1;end endtask
initial begin reset;re=1;for(i=0;i<8;i=i+1)begin ra=i;step;end
for(j=0;j<8;j=j+1)begin we=1;re=1;for(i=0;i<8;i=i+1)begin wa=i;ra=i;wd=(i*13+j*7)&63;step;end end
for(i=8;i<256;i=i+1)begin we=1;wa=i;wd=i;re=1;ra=i;step;end
we=0;for(i=0;i<8;i=i+1)begin ra=i;step;end
for(i=0;i<2400;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);
we=rng[0];re=rng[1];wa=(i%5==0)?rng[15:8]:rng[4:2];ra=(i%7==0)?rng[23:16]:rng[7:5];wd=rng[29:24];step;
if(i%211==0)reset;end we=0;re=1;reset;for(i=0;i<8;i=i+1)begin ra=i;step;end $display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000;$fatal(1,"WATCHDOG");end
endmodule
