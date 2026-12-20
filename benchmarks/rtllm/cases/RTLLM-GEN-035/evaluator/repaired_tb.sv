
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0,rst_n=1;wire[15:0] divided;integer n,j,phase;reg expected;
genvar g;
generate for(g=0;g<16;g=g+1) begin: bank
 freq_divbyeven #(.NUM_DIV((g+1)*2)) dut(clk,rst_n,divided[g]);
end endgenerate
task clear_state;
 begin clk=0;rst_n=0;#1;if(divided !== 16'b0)$fatal(1,"divider reset");rst_n=1;#1;end
endtask
task tick(input integer cycle);
 begin #2;clk=1;#1;for(j=0;j<16;j=j+1)begin expected=((cycle/(j+1))%2);
  if(divided[j] !== expected)$fatal(1,"NUM_DIV=%0d cycle=%0d got=%b expected=%b",(j+1)*2,cycle,divided[j],expected);end
  clk=0;#1;end
endtask
initial begin
 clear_state;for(n=1;n<=128;n=n+1)tick(n);
$display("VAI_RTL_GROUP __TOKEN__ all_even_parameters_2_to_32");
 for(phase=1;phase<=16;phase=phase+1)begin clear_state;for(n=1;n<=phase;n=n+1)tick(n);clear_state;for(n=1;n<=40;n=n+1)tick(n);end
$display("VAI_RTL_GROUP __TOKEN__ async_reset_and_restart");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
