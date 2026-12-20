`timescale 1ns/1ps
module vai_contract_tb;
reg Clk=0,Rst=0,EN=1,RW=1;reg[3:0] dataIn=0;wire EMPTY,FULL;wire[3:0] dataOut;integer i,j,n=0;reg[3:0] mem[0:3],expected;
LIFObuffer dut(dataIn,RW,EN,Rst,Clk,EMPTY,FULL,dataOut);
task tick;begin #5;Clk=1;#1;#4;Clk=0;end endtask
task flags;begin if(EMPTY!==(n==0)||FULL!==(n==4))$fatal(1,"LIFO flags n=%0d empty=%b full=%b",n,EMPTY,FULL);end endtask
initial begin Rst=1;tick;Rst=0;RW=1;tick;flags;
for(j=0;j<20;j=j+1)begin
for(i=0;i<4;i=i+1)begin RW=0;dataIn=(j*7+i*3)&15;mem[n]=dataIn;n=n+1;tick;flags;end
dataIn=15;tick;flags;
EN=0;RW=1;repeat(3)tick;flags;
Rst=1;repeat(2)tick;flags;Rst=0;EN=1;
for(i=0;i<4;i=i+1)begin RW=1;n=n-1;expected=mem[n];tick;flags;if(dataOut!==expected)$fatal(1,"LIFO order got=%h expected=%h",dataOut,expected);end
tick;flags;end
RW=0;dataIn=7;n=1;tick;Rst=1;tick;Rst=0;RW=1;n=0;tick;flags;$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
