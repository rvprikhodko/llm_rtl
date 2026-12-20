`timescale 1ns/1ps
module vai_contract_tb;
reg [15:0] a,b; reg Cin; wire [15:0] y; wire Co; reg [16:0] e; integer i; adder_16bit dut(.a(a),.b(b),.Cin(Cin),.y(y),.Co(Co)); initial begin for(i=0;i<256;i=i+1) begin a=(i*16'h9e37)^16'h8001; b=(i*16'h7f4b)^16'hffff; Cin=i[0]; #1; e={1'b0,a}+{1'b0,b}+Cin; if({Co,y}!==e)$fatal(1,"add16 vector=%0d",i); end $display("VAI_CONTRACT_OK"); $finish; end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
