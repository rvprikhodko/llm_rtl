`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst=0; reg [31:0] a=0,b=0; wire [31:0] c; always #5 clk=~clk; pe d(clk,rst,a,b,c);
initial begin #1 rst=1;#1;if(c!==0)$fatal(1,"async reset");rst=0;a=7;b=9;@(posedge clk);#1;if(c!==63)$fatal(1,"product");@(negedge clk);a=32'hffffffff;b=2;@(posedge clk);#1;if(c!==61)$fatal(1,"wrap accumulation");$display("VAI_CONTRACT_OK");$finish;end
initial begin #100;$fatal(1,"watchdog");end
endmodule