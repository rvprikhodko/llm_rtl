`timescale 1ns/1ps
module vai_contract_tb;
reg [3:0] A,B; reg Cin; wire [3:0] Sum; wire Cout; integer a,b,c; reg [4:0] e; adder_bcd dut(.A(A),.B(B),.Cin(Cin),.Sum(Sum),.Cout(Cout)); initial begin for(a=0;a<10;a=a+1) for(b=0;b<10;b=b+1) for(c=0;c<2;c=c+1) begin A=a; B=b; Cin=c; #1; e=a+b+c; if(e>9)e=e+6; if({Cout,Sum}!==e)$fatal(1,"BCD a=%0d b=%0d cin=%0d",a,b,c); end $display("VAI_CONTRACT_OK"); $finish; end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
