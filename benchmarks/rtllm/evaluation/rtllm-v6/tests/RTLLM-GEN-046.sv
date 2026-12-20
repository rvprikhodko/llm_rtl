`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst=0; reg [1:0] fetch=0; reg [7:0] data=0; wire [2:0] ins; wire [4:0] ad1; wire [7:0] ad2; always #5 clk=~clk;
instr_reg d(clk,rst,fetch,data,ins,ad1,ad2);
initial begin @(posedge clk); #1; if({ins,ad1,ad2}!==0)$fatal(1,"active-low reset"); rst=1;
@(negedge clk);fetch=1;data=8'hB5; @(posedge clk);#1;if(ins!==3'b101||ad1!==5'b10101)$fatal(1,"p1");
@(negedge clk);fetch=2;data=8'h39; @(posedge clk);#1;if(ad2!==8'h39||ins!==3'b101||ad1!==5'b10101)$fatal(1,"p2");
@(negedge clk);fetch=3;data=0;@(posedge clk);#1;if(ad2!==8'h39)$fatal(1,"hold");$display("VAI_CONTRACT_OK");$finish;end
initial begin #100;$fatal(1,"watchdog");end
endmodule