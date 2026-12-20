`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg d=0;wire [7:0] q;reg [7:0] model=0;integer i;
right_shifter dut(.clk(clk),.d(d),.q(q));
task tick(input bit bit_in);begin d=bit_in;#5;clk=1;model={bit_in,model[7:1]};#1;if(q!==model)$fatal(1,"shift mismatch d=%b q=%0d expected=%0d",bit_in,q,model);#4;clk=0;end endtask
initial begin #1;if(q!==0)$fatal(1,"initial value");for(i=0;i<8;i=i+1)tick(1);for(i=0;i<8;i=i+1)tick(0);for(i=0;i<128;i=i+1)tick((i^(i>>1)^(i>>3)^(i>>5))&1);$display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
