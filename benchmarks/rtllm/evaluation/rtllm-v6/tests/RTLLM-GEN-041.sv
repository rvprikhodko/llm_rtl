`timescale 1ns/1ps
module vai_contract_tb;
reg ca=0,cb=0,ar=1,br=1,en=0; reg [3:0] x=0; wire [3:0] y;
always #7 ca=~ca; always #5 cb=~cb; synchronizer d(ca,cb,ar,br,x,en,y);
integer i;
initial begin #1 ar=0;br=0; #1; if(y!==0) $fatal(1,"reset"); ar=1;br=1;
@(negedge ca); x=4'hA; en=1; @(posedge ca);
repeat(3) @(posedge cb); #1; if(y!==4'hA) $fatal(1,"enabled capture after 3 clk_b cycles");
@(negedge ca); en=0;
@(negedge ca); x=4'h5; @(posedge ca); repeat(3) @(posedge cb); #1; if(y!==4'hA) $fatal(1,"hold");
$display("VAI_CONTRACT_OK"); $finish; end
initial begin #300; $fatal(1,"watchdog"); end
endmodule