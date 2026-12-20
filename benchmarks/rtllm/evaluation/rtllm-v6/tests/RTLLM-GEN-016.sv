`timescale 1ns/1ps
module vai_contract_tb;
reg [7:0] A,B; wire [15:0] product; integer i,j; reg [15:0] e; multi_8bit dut(.A(A),.B(B),.product(product)); initial begin for(i=0;i<256;i=i+1)for(j=0;j<256;j=j+1)begin A=i;B=j;#1;e=i*j;if(product!==e)$fatal(1,"mul A=%0d B=%0d got=%h exp=%h",i,j,product,e);end $display("VAI_CONTRACT_OK");$finish;end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
