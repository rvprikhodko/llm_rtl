`timescale 1ns/1ps
module vai_contract_tb;
reg [7:0] a,b; reg cin; wire [7:0] sum; wire cout; reg [8:0] e; integer i,j,k; adder_8bit dut(.a(a),.b(b),.cin(cin),.sum(sum),.cout(cout)); initial begin for(i=0;i<256;i=i+1) for(j=0;j<256;j=j+1) for(k=0;k<2;k=k+1) begin a=i;b=j;cin=k;#1;e=a+b+cin;if({cout,sum}!==e)$fatal(1,"add8");end $display("VAI_CONTRACT_OK");$finish;end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
