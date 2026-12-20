`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,din_serial=0,din_valid=0;wire[7:0] dout_parallel;wire dout_valid;
reg[7:0] word=0,expected=0;integer count=0,i,outputs=0;reg due=0;
serial2parallel dut(clk,rst_n,din_serial,din_valid,dout_parallel,dout_valid);
initial begin #1;rst_n=0;#1;if(dout_valid!==0 || dout_parallel!==0)$fatal(1,"S2P reset");rst_n=1;
for(i=0;i<1500;i=i+1)begin din_serial=((i*29)^(i>>2)^(i>>5))&1;din_valid=(i%7!=2 && i%11!=5);
#3;clk=1;if(count==8)begin expected=word;count=0;word=0;due=1;end else begin due=0;if(din_valid)begin word={word[6:0],din_serial};count=count+1;end end
#1;if(dout_valid!==due)$fatal(1,"S2P valid cycle=%0d",i);if(due)begin outputs=outputs+1;if(dout_parallel!==expected)$fatal(1,"S2P order/input ignored");end
#4;clk=0;end if(outputs<80)$fatal(1,"S2P missing groups");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000; $fatal(1,"WATCHDOG"); end
endmodule
