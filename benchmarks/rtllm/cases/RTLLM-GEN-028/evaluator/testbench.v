`timescale 1ns/1ps
module vai_contract_tb;
reg CLK=0,RST=0,IN=0;wire MATCH;reg[3:0]history=0;integer count=0,i,match_count=0;reg expected;reg[31:0]rng=32'h53a91f27;reg[8:0]example=9'b100110011;
fsm dut(IN,MATCH,CLK,RST);
task reset;begin RST=1;#1;if(MATCH!==0)$fatal(1,"FSM reset");history=0;count=0;#1;RST=0;end endtask
task observe(input bit_value);begin IN=bit_value;#1;expected=(count>=4 && history==4'b1001 && IN);
if(MATCH!==expected)$fatal(1,"FSM Mealy pre-edge count=%0d history=%b IN=%b got=%b expected=%b",count,history,IN,MATCH,expected);end endtask
initial begin reset;
for(i=0;i<3000;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);
if(i<9)observe(example[8-i]);else begin observe(rng[0]);observe(~rng[0]);observe(rng[0]);end
if(expected)match_count=match_count+1;#1;CLK=1;history={history[2:0],IN};count=count+1;#1;CLK=0;
if(i>9 && i%271==0)reset;end if(match_count<20)$fatal(1,"FSM insufficient detections");reset;$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000;$fatal(1,"WATCHDOG");end
endmodule
