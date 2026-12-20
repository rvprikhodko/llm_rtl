`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1; wire [4:0] wave; always #5 clk=~clk; signal_generator d(clk,rst_n,wave); integer i;
initial begin #1 rst_n=0;#1;if(wave!==0)$fatal(1,"reset");rst_n=1;
for(i=1;i<=65;i=i+1)begin
@(posedge clk);#1;
if(i<=31) begin if(wave!==i)$fatal(1,"rise i=%0d wave=%0d",i,wave); end
else if(i==32) begin if(wave!==31)$fatal(1,"top hold wave=%0d",wave); end
else if(i<=63) begin if(wave!==(63-i))$fatal(1,"fall i=%0d wave=%0d",i,wave); end
else if(i==64) begin if(wave!==0)$fatal(1,"bottom hold wave=%0d",wave); end
else if(wave!==(i-64))$fatal(1,"rise after bottom hold i=%0d wave=%0d",i,wave);
end
$display("VAI_CONTRACT_OK");$finish;end
initial begin #700;$fatal(1,"watchdog");end
endmodule