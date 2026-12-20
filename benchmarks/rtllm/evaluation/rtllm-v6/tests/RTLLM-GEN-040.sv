`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,data_in=0;wire data_out;reg[1:0] history=0;reg expected;integer i;reg[8:0] example=9'b010100101;
pulse_detect dut(clk,rst_n,data_in,data_out);
initial begin #1;rst_n=0;#1;if(data_out!==0)$fatal(1,"PULSE reset");rst_n=1;
for(i=0;i<1600;i=i+1)begin data_in=(i<2)?0:(i<11?example[10-i]:(((i*53)^(i>>2)^(i>>5))&1));expected=(history==2'b01 && data_in==0);
#3;clk=1;history={history[0],data_in};#1;if(data_out!==expected)$fatal(1,"PULSE sampled 010 cycle=%0d got=%b expected=%b",i,data_out,expected);#4;clk=0;end
#1;rst_n=0;#1;if(data_out!==0)$fatal(1,"PULSE reset after stream");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
