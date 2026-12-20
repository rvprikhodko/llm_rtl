`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0;reg reset=0,up_down=1; wire [15:0] count; reg [15:0] model=0; integer i;
up_down_counter dut(.clk(clk),.reset(reset),.up_down(up_down),.count(count));
task tick;begin #5 clk=1;if(reset)model=0;else if(up_down)model=model+1;else model=model-1;#1;if(count!==model)$fatal(1,"up/down mismatch");#4 clk=0;end endtask
initial begin reset=1;tick;reset=0;up_down=0;tick;up_down=1;for(i=0;i<65540;i=i+1)tick;up_down=0;for(i=0;i<7;i=i+1)tick;$display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
