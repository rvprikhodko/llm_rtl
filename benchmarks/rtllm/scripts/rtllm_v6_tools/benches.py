"""Независимые скрытые модели: только публичные порты, без внутренней иерархии DUT."""
def wrap(body):
    return '`timescale 1ns/1ps\nmodule vai_contract_tb;\n'+body+'\ninitial begin #50000000;$fatal(1,"WATCHDOG");end\nendmodule\n'
END='$display("VAI_CONTRACT_OK");$finish;'
def build(n):
    if n==17:return wrap('''reg clk=0,reset=0;reg[7:0]a=0,b=0;wire[15:0]p;wire rdy;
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
'''+END+'end')
    if n==43:return wrap('''reg clk=0,rst_n=1,valid_in=0;reg[7:0]data_in=0;wire valid_out;wire[15:0]data_out;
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
if(outputs<65536)$fatal(1,"WIDTH missing complete enumeration");'''+END+'end')
    raise KeyError(n)
