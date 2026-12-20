`timescale 1ns/1ps
module vai_contract_tb;
wire[7:0]done;fixed_checker #(.N(2),.Q(0)) t0(done[0]);fixed_checker #(.N(4),.Q(1)) t1(done[1]);fixed_checker #(.N(8),.Q(0)) t2(done[2]);fixed_checker #(.N(8),.Q(3)) t3(done[3]);fixed_checker #(.N(12),.Q(10)) t4(done[4]);fixed_checker #(.N(16),.Q(7)) t5(done[5]);fixed_checker #(.N(32),.Q(0)) t6(done[6]);fixed_checker #(.N(32),.Q(15)) t7(done[7]);
initial begin wait(&done);$display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000;$fatal(1,"WATCHDOG");end
endmodule
module fixed_checker #(parameter N=8,Q=3)(output reg done=0);
reg[N-1:0]a,b;wire[N-1:0]c;reg[N-1:0]expected;reg signed[63:0]av,bv,total;reg[63:0]mag;integer i,j;reg[31:0]rng=32'h02819129;
localparam[63:0]M=(64'd1<<(N-1))-1;localparam[63:0]SIGN=(64'd1<<(N-1));
fixed_point_subtractor #(.N(N),.Q(Q)) dut(a,b,c);
task check(input[63:0]aa,bb);begin a=aa;b=bb;av=(aa&M);bv=(bb&M);if(aa&SIGN)av=-av;if(bb&SIGN)bv=-bv;total=av-bv;mag=total<0?-total:total;if(mag>M)mag=M;
expected=mag;if(total<0 && mag!=0)expected=mag|SIGN;#1;if(c!==expected)$fatal(1,"FIXED N=%0d Q=%0d a=%h b=%h got=%h expected=%h",N,Q,a,b,c,expected);end endtask
initial begin a=1;b=2;#1;
check(0,0);check(SIGN,0);check(0,SIGN);check(SIGN,SIGN);check(M,1);check(M,M);check(SIGN|M,1);check(SIGN|M,SIGN|M);check(2,5);check(SIGN|2,SIGN|5);check(SIGN|5,3);check(M,SIGN|M);
if(N<=8)begin for(i=0;i<(1<<N);i=i+1)for(j=0;j<(1<<N);j=j+1)check(i,j);end
else for(i=0;i<2400;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);a=rng;rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);check(a,rng);end done=1;end endmodule
