`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;wire[2:0] q;integer i,k;integer len[0:2],lev[0:2],started[0:2],cycles[0:2],half[0:2];
freq_divbyodd a(clk,rst_n,q[0]);freq_divbyodd #(.NUM_DIV(3)) b(clk,rst_n,q[1]);freq_divbyodd #(.NUM_DIV(7)) c(clk,rst_n,q[2]);
initial begin half[0]=5;half[1]=3;half[2]=7;for(k=0;k<3;k=k+1)begin len[k]=0;lev[k]=1;started[k]=0;cycles[k]=0;end
#1;rst_n=0;#1;if(q!==3'b111)$fatal(1,"ODD async reset");rst_n=1;
for(i=0;i<400;i=i+1)begin #4;clk=~clk;#1;for(k=0;k<3;k=k+1)begin
if(q[k]!==0&&q[k]!==1)$fatal(1,"ODD unknown");
if(!started[k])begin if(q[k]==0)begin started[k]=1;lev[k]=0;len[k]=1;end end
else if(q[k]==lev[k])len[k]=len[k]+1;
else begin if(len[k]!=half[k])$fatal(1,"ODD width divisor=%0d level=%0d len=%0d",half[k],lev[k],len[k]);cycles[k]=cycles[k]+1;lev[k]=q[k];len[k]=1;end end end
for(k=0;k<3;k=k+1)if(cycles[k]<20)$fatal(1,"ODD no waveform");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
