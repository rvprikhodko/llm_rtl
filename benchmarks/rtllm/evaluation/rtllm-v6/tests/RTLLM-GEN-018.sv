`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;reg[3:0] mul_a=0,mul_b=0;wire[7:0] mul_out;reg[7:0] expected=0,next_expected=0;integer i;
multi_pipe_4bit #(.size(4)) dut(clk,rst_n,mul_a,mul_b,mul_out);
initial begin #1;rst_n=0;#1;if(mul_out!==0)$fatal(1,"MUL4 reset");rst_n=1;
for(i=0;i<514;i=i+1)begin mul_a=(i>>4)&15;mul_b=i&15;#3;clk=1;expected=next_expected;next_expected=mul_a*mul_b;#1;
if(mul_out!==expected)$fatal(1,"MUL4 two register levels cycle=%0d got=%0d expected=%0d",i,mul_out,expected);#4;clk=0;end
rst_n=0;#1;if(mul_out!==0)$fatal(1,"MUL4 async reset after stream");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
