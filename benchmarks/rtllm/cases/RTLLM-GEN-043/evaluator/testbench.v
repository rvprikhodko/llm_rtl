`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,valid_in=0;reg[7:0]data_in=0;wire valid_out;wire[15:0]data_out;
reg half=0,due=0,ev=0;reg[7:0]first=0;reg[15:0]pending=0,visible=0;integer i,j,outputs=0;reg[31:0]rng=32'h43017129;
width_8to16 dut(clk,rst_n,valid_in,data_in,valid_out,data_out);
task observe;begin if(valid_out!==ev || data_out!==visible)$fatal(1,"WIDTH valid=%b data=%h expected=%b/%h",valid_out,data_out,ev,visible);end endtask
task clear;begin #1;rst_n=0;half=0;due=0;first=0;pending=0;visible=0;ev=0;#1;observe;
valid_in=1;data_in=8'hfe;clk=1;#1;observe;clk=0;#1;rst_n=1;#1;observe;end endtask
task clear_pulse;begin #1;rst_n=0;half=0;due=0;first=0;pending=0;visible=0;ev=0;#1;observe;#1;rst_n=1;#1;observe;end endtask
task step(input vin,input[7:0]value);begin valid_in=vin;data_in=value;#1;observe;
ev=due;if(due)begin visible=pending;outputs=outputs+1;end due=0;
if(vin)begin if(half)begin pending={first,value};due=1;half=0;end else begin first=value;half=1;end end
clk=1;#1;observe;data_in=~value;valid_in=~vin;#1;observe;clk=0;#1;observe;end endtask
initial begin clear;
step(1,8'h12);step(1,8'hA5);step(1,8'h34);step(1,8'hBC);step(0,0);step(0,0);
// Все 65536 пары в непрерывном входном потоке, без пауз на выдаче.
for(i=0;i<65536;i=i+1)begin step(1,(i>>8)&255);step(1,i&255);end step(0,0);step(0,0);
// Разные паузы и случайные valid; невалидные data_in постоянно меняются.
for(i=0;i<4000;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);step(rng[0],rng[15:8]);end
if(half)step(1,8'hcd);step(0,0);step(0,0);
step(1,8'h5a);for(i=0;i<129;i=i+1)step(0,i);step(1,8'ha5);step(0,0);step(0,0);
// Отмена первого байта при reset.
step(1,8'h12);clear_pulse;step(1,8'hA5);step(0,0);step(1,8'hBC);step(0,0);step(0,0);
// Отмена уже собранного, но ещё не выданного слова.
step(1,8'hde);step(1,8'had);clear_pulse;step(0,0);step(0,0);step(1,8'hbe);step(1,8'hef);step(0,0);step(0,0);
for(j=0;j<20;j=j+1)begin step(1,j);if(j%2==0)clear_pulse;end clear;
if(outputs<65536)$fatal(1,"WIDTH missing complete enumeration");$display("VAI_CONTRACT_OK");$finish;end
initial begin #50000000;$fatal(1,"WATCHDOG");end
endmodule
