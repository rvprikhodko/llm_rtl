`timescale 1ns/1ps
module vai_contract_tb;
reg clk=0,rst_n=1;wire[15:0] q;integer n,j,phase;reg expected;
genvar g;
generate for(g=0;g<16;g=g+1)begin: dividers
 freq_divbyeven #(.NUM_DIV(2*(g+1))) dut(clk,rst_n,q[g]);
end endgenerate
task clear_all;
 begin clk=0;#1;rst_n=0;#1;
 if(q!==16'b0)$fatal(1,"all even dividers async reset");
 rst_n=1;#1;end
endtask
task tick(input integer cycle);
 begin #2;clk=1;#1;
 for(j=0;j<16;j=j+1)begin
 expected=((cycle/(j+1))%2);
 if(q[j]!==expected)$fatal(1,"NUM_DIV=%0d edge=%0d got=%b expected=%b",2*(j+1),cycle,q[j],expected);
 end
 clk=0;#1;end
endtask
initial begin
 clear_all;for(n=1;n<=128;n=n+1)tick(n);
 for(phase=1;phase<=16;phase=phase+1)begin
 clear_all;for(n=1;n<=phase;n=n+1)tick(n);
 clear_all;for(n=1;n<=40;n=n+1)tick(n);
 end
 $display("VAI_CONTRACT_OK");$finish;
end
initial begin #1000000;$fatal(1,"watchdog");end
endmodule
