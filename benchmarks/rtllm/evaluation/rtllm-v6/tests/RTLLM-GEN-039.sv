`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1,a=0; wire rise,down; always #5 clk=~clk; edge_detect d(clk,rst_n,a,rise,down);
initial begin #1 rst_n=0; #1; if({rise,down}!==0) $fatal(1,"reset"); rst_n=1;
@(posedge clk); #1; if({rise,down}!==0) $fatal(1,"stable"); a=1; @(posedge clk); #1; if({rise,down}!==2'b10) $fatal(1,"rise"); @(posedge clk); #1; if({rise,down}!==0) $fatal(1,"pulse width"); a=0; @(posedge clk); #1; if({rise,down}!==2'b01) $fatal(1,"down"); #1 rst_n=0; #1; if({rise,down}!==0) $fatal(1,"async"); $display("VAI_CONTRACT_OK"); $finish; end
initial begin #200; $fatal(1,"watchdog"); end
endmodule