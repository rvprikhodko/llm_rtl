`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,reset=0;reg[7:0]a=0,b=0;wire[15:0]p;wire rdy;
integer i,j,k,ia,ib;reg[15:0]expected;reg[31:0]rng=32'h17043b91;reg pulse_mode=0;
multi_booth_8bit dut(p,rdy,clk,reset,a,b);
task check_outputs(input ready,input[15:0]value);begin if(rdy!==ready || p!==value)$fatal(1,"MUL rdy=%b p=%h expected=%b/%h",rdy,p,ready,value);end endtask
task tick;begin #2;clk=1;#1;#2;clk=0;#1;end endtask
task clear;begin #1;reset=1;#1;check_outputs(0,0);a=~a;b=~b;tick;check_outputs(0,0);#1;reset=0;#1;check_outputs(0,0);end endtask
task clear_pulse;begin #1;reset=1;#1;check_outputs(0,0);a=~a;b=~b;#1;reset=0;#1;check_outputs(0,0);end endtask
task operation(input[7:0]x,y);begin if(pulse_mode)clear_pulse;else clear;a=x;b=y;ia=x;ib=y;if(x[7])ia=ia-256;if(y[7])ib=ib-256;expected=ia*ib;
tick;check_outputs(0,0);
for(k=1;k<=6;k=k+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);a=rng[7:0];b=rng[15:8];
tick;if(k<4)check_outputs(0,0);else check_outputs(1,expected);
#1;a=~a;b=~b;#1;if(k<4)check_outputs(0,0);else check_outputs(1,expected);end end endtask
initial begin
operation(0,0);operation(128,128);operation(128,127);operation(255,255);operation(1,255);
for(i=0;i<256;i=i+1)for(j=0;j<256;j=j+1)operation(i,j);
// Сброс на каждой незавершённой фазе, затем новая операция.
for(i=0;i<5;i=i+1)begin clear;a=8'h81;b=8'h7f;tick;for(j=0;j<i;j=j+1)tick;pulse_mode=1;operation(7+i,13);pulse_mode=0;end
pulse_mode=1;operation(128,255);operation(0,127);pulse_mode=0;
$display("VAI_CONTRACT_OK");$finish;end
initial begin #50000000;$fatal(1,"WATCHDOG");end
endmodule
