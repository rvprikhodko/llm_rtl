`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,pass_request=0;wire[7:0]clock;wire red,yellow,green;integer state=0,left=10,i,transitions=0;reg[31:0]rng=32'h77421a91;
traffic_light dut(rst_n,clk,pass_request,clock,red,yellow,green);
task check;begin if(clock!==left || red!==(state==0) || green!==(state==1) || yellow!==(state==2))$fatal(1,"TRAFFIC state=%0d left=%0d got clock=%0d rgb=%b%b%b",state,left,clock,red,green,yellow);end endtask
task reset;begin rst_n=0;state=0;left=10;#1;check;#1;rst_n=1;end endtask
initial begin reset;
for(i=0;i<6500;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);
pass_request=(i<500)?0:(i<1000)?1:(i<1500)?(state==1 && left<=10):(i<2000)?(state==1 && left==11):rng[0];
#3;clk=1;if(left==1)begin transitions=transitions+1;case(state)0:begin state=1;left=60;end 1:begin state=2;left=5;end default:begin state=0;left=10;end endcase end
else if(state==1 && pass_request && left>10)left=10;else left=left-1;
#1;check;#3;clk=0;#1;check;if(i%503==499)reset;end if(transitions<150)$fatal(1,"TRAFFIC insufficient phase transitions");$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000;$fatal(1,"WATCHDOG");end
endmodule
