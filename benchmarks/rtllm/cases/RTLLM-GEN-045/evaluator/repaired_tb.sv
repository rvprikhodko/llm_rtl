
`timescale 1ns/1ps
module benchmark_tb;

wire[3:0] clocks;genvar g;integer n,j;reg expected;
generate for(g=0;g<4;g=g+1)begin: bank
 clkgenerator #(.PERIOD(2+4*g)) dut(clocks[g]);
end endgenerate
initial begin
 // Check between transitions at n+0.1 ns, never in the event scheduling race.
 #0.1;if(clocks !== 4'b0)$fatal(1,"clock initial state");
 for(n=1;n<=140;n=n+1)begin #1;
  for(j=0;j<4;j=j+1)begin expected=((n/(1+2*j))%2);
   if(clocks[j] !== expected)$fatal(1,"clock PERIOD=%0d time=%0d got=%b expected=%b",2+4*j,n,clocks[j],expected);end
 end
$display("VAI_RTL_GROUP __TOKEN__ initial_zero");$display("VAI_RTL_GROUP __TOKEN__ four_even_periods");$display("VAI_RTL_GROUP __TOKEN__ transition_timing");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
