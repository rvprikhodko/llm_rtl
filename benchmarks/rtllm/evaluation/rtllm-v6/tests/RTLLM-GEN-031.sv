`timescale 1ns/1ps
module vai_contract_tb;
reg [7:0] in;reg [2:0] ctrl;wire [7:0] out;integer i,c,errors;
barrel_shifter uut(.in(in),.ctrl(ctrl),.out(out));
initial begin errors=0; for(c=0;c<8;c=c+1)for(i=0;i<256;i=i+1)begin in=i;ctrl=c;#1;if(out !== (i>>c))errors=errors+1;end
if(errors!=0)$fatal(1,"exhaustive mismatches=%0d",errors);$display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
