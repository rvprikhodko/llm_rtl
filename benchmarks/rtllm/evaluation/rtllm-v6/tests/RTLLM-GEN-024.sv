`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg rst_n=1, valid_count=0; wire [3:0] out; reg [3:0] model=0; integer i;
counter_12 dut(.rst_n(rst_n),.clk(clk),.valid_count(valid_count),.out(out));
task tick; begin #5 clk=1; if(!rst_n) model=0; else if(valid_count) model=(model==11)?0:model+1; #1; if(out!==model)$fatal(1,"counter mismatch"); #4 clk=0; end endtask
initial begin rst_n=0;tick; rst_n=1; for(i=0;i<35;i=i+1)begin valid_count=(i%5!=2);tick;end valid_count=0;for(i=0;i<3;i=i+1)tick; rst_n=0;tick; $display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
