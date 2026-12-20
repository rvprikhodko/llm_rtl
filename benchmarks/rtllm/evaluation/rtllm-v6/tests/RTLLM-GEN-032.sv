`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg rst=0; wire [3:0] out; reg [3:0] model=0; integer i;
LFSR dut(.clk(clk),.rst(rst),.out(out));
task tick;begin #5 clk=1;if(rst)model=0;else model={model[2:0],~(model[3]^model[2])};#1;if(out!==model)$fatal(1,"LFSR recurrence mismatch");#4 clk=0;end endtask
initial begin rst=1;tick;rst=0;for(i=0;i<40;i=i+1)tick;rst=1;tick;rst=0;for(i=0;i<40;i=i+1)tick;$display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
