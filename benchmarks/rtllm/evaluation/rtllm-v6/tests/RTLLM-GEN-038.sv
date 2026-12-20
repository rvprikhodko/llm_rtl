`timescale 1ns/1ps
module vai_contract_tb;
reg CLK=0,RST=0; wire [5:0] H,M,S; always #5 CLK=~CLK;
calendar d(CLK,RST,H,M,S); integer i;
initial begin RST=1; #1; if({H,M,S}!==0) $fatal(1,"reset"); RST=0;
for(i=0;i<86400;i=i+1) begin @(posedge CLK); #1; if(S !== ((i+1)%60) || M !== (((i+1)/60)%60) || H !== (((i+1)/3600)%24)) $fatal(1,"calendar step %0d got %0d:%0d:%0d",i,H,M,S); end
$display("VAI_CONTRACT_OK"); $finish; end
initial begin #900000; $fatal(1,"watchdog"); end
endmodule