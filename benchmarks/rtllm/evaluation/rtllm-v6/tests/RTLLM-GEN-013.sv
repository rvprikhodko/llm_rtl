`timescale 1ns/1ps
module vai_contract_tb;
reg [15:0] A; reg [7:0] B; wire [15:0] result,odd; integer i; div_16bit dut(.A(A),.B(B),.result(result),.odd(odd)); initial begin for(i=0;i<512;i=i+1) begin A=i*16'h9e37; B=(i%255)+1; #1; if(result!==A/B || odd!==A%B)$fatal(1,"div A=%0d B=%0d",A,B); end A=16'hffff;B=8'hff;#1;if(result!==A/B||odd!==A%B)$fatal(1,"div max");$display("VAI_CONTRACT_OK");$finish;end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
