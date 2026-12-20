`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=0,start=0; reg [15:0] ain,bin; wire [31:0] yout; wire done; integer t; reg [31:0] expected; always #5 clk=~clk; multi_16bit dut(.clk(clk),.rst_n(rst_n),.start(start),.ain(ain),.bin(bin),.yout(yout),.done(done)); task check(input [15:0] aa,input [15:0] bb); begin @(negedge clk);start=0;rst_n=0;repeat(2)@(negedge clk);rst_n=1;@(negedge clk);ain=aa;bin=bb;start=1;expected=aa*bb;t=0;while(done!==1'b1 && t<20)begin @(posedge clk);#1;t=t+1;end if(done!==1'b1)$fatal(1,"done timeout");if(yout!==expected)$fatal(1,"mul a=%h b=%h got=%h exp=%h",aa,bb,yout,expected);@(negedge clk);start=0;end endtask initial begin repeat(2)@(negedge clk);check(0,16'hffff);check(1,16'hffff);check(16'h8000,2);check(16'hffff,16'hffff);check(16'h0101,16'h8080);$display("VAI_CONTRACT_OK");$finish;end
initial begin #1000000; $fatal(1, "watchdog"); end
endmodule
