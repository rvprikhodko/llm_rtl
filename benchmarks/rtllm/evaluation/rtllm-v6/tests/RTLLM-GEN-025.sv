`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;wire[63:0] Q;reg[63:0] model=0;integer i,phase;
JC_counter dut(.clk(clk),.rst_n(rst_n),.Q(Q));
task tick;
 begin #3;clk=1;if(!rst_n)model=0;else model={~model[0],model[63:1]};
 #1;if(Q!==model)$fatal(1,"Johnson recurrence mismatch");#2;clk=0;end
endtask
task async_clear;
 begin clk=0;#1;rst_n=0;model=0;#1;
 if(Q!==64'b0)$fatal(1,"async reset between clock edges Q=%h",Q);
 #1;rst_n=1;#1;end
endtask
initial begin
 async_clear;
 for(i=0;i<260;i=i+1)tick;
 for(phase=1;phase<=65;phase=phase+1)begin
  async_clear;for(i=0;i<phase;i=i+1)tick;
  async_clear;tick;
 end
 $display("VAI_CONTRACT_OK");$finish;
end
initial begin #2000000;$fatal(1,"watchdog");end
endmodule
