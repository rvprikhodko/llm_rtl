`timescale 1ns/1ps
module vai_contract_tb;
reg [32:1] A,B; wire [32:1] S; wire C32; reg [32:0] e; integer i; adder_32bit dut(.A(A),.B(B),.S(S),.C32(C32)); initial begin for(i=0;i<32;i=i+1) begin A=32'b1<<i; B=A-1; #1; e={1'b0,A}+{1'b0,B}; if({C32,S}!==e)$fatal(1,"carry boundary %0d",i); end for(i=0;i<256;i=i+1) begin A=i*32'h9e3779b9; B=(i*32'h7f4a7c15)^32'hffffffff; #1; e={1'b0,A}+{1'b0,B}; if({C32,S}!==e)$fatal(1,"add32 random"); end $display("VAI_CONTRACT_OK"); $finish; end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
