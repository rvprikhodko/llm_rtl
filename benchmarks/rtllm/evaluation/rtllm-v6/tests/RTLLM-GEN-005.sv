`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;reg[3:0] d=0;wire valid_out,dout;integer i,phase=-1,frames=0;reg[3:0] captured;
parallel2serial dut(clk,rst_n,d,valid_out,dout);
initial begin #1;rst_n=0;#1;rst_n=1;
for(i=0;i<160;i=i+1)begin d=(i*7+(i>>2)+5)&15;#3;clk=1;#1;
if(valid_out!==0 && valid_out!==1)$fatal(1,"P2S unknown valid");
if(valid_out)begin
if(phase>=0 && phase!=3)$fatal(1,"P2S frame interval");phase=0;captured=d;frames=frames+1;
if(dout!==captured[3])$fatal(1,"P2S MSB at load");end
else if(phase>=0)begin phase=phase+1;if(phase>3)$fatal(1,"P2S missing next frame");if(dout!==captured[3-phase])$fatal(1,"P2S captured word bit=%0d",phase);end
#4;clk=0;end
if(frames<30)$fatal(1,"P2S missing frames");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
