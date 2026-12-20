`timescale 1ns/1ps
module vai_contract_tb;
reg [63:0] A,B; wire [63:0] result; wire overflow; integer i; reg signed [64:0] exact; reg ov_model;
sub_64bit dut(.A(A),.B(B),.result(result),.overflow(overflow));
task check; begin #1; exact=$signed(A)-$signed(B); ov_model=(A[63] != B[63]) && (result[63] != A[63]); if(result !== exact[63:0] || overflow !== ov_model) $fatal(1,"sub mismatch"); end endtask
initial begin A=0;B=0;check; A=64'h7fffffffffffffff;B=64'hffffffffffffffff;check; A=64'h8000000000000000;B=1;check; A=9;B=17;check;
for(i=0;i<128;i=i+1)begin A=({$random,$random});B=({$random,$random});check;end $display("VAI_CONTRACT_OK");$finish;end
initial begin #2000000; $fatal(1, "watchdog timeout"); end
endmodule
