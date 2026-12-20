`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,mul_en_in=0;reg[7:0] mul_a=0,mul_b=0;wire mul_en_out;wire[15:0] mul_out;
integer expected[0:1023];integer head=0,tail=0,i,age=0;multi_pipe_8bit dut(clk,rst_n,mul_a,mul_b,mul_en_in,mul_en_out,mul_out);
initial begin #1;rst_n=0;#1;if(mul_en_out!==0||mul_out!==0)$fatal(1,"MUL8 reset");rst_n=1;
for(i=0;i<800;i=i+1)begin mul_en_in=(i<720 && i%7!=2 && i%11!=5);mul_a=(i*71+255)&255;mul_b=(i*131+193)&255;
#3;clk=1;if(mul_en_in)begin expected[tail]=mul_a*mul_b;tail=tail+1;end
#1;if(mul_en_out!==0 && mul_en_out!==1)$fatal(1,"MUL8 unknown enable");
if(mul_en_out)begin if(head>=tail)$fatal(1,"MUL8 unexpected output");if(mul_out!==expected[head])$fatal(1,"MUL8 queue=%0d got=%0d expected=%0d",head,mul_out,expected[head]);head=head+1;age=0;end
else if(mul_out!==0)$fatal(1,"MUL8 disabled output is not zero");
if(head<tail)age=age+1;else age=0;if(age>32)$fatal(1,"MUL8 no progress within 32 clocks");#4;clk=0;end
if(head!=tail || head<500)$fatal(1,"MUL8 queue not drained");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
