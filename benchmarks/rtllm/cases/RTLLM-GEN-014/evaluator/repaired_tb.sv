
`timescale 1ns/1ps
module benchmark_tb;

reg clk=0,rst=0,sign=0,opn_valid=0,res_ready=0;
reg[7:0] dividend=0,divisor=1;wire res_valid;wire[15:0] result;
integer aa,bb,ss,n,cycles;reg[31:0] seed=32'h4689;
radix2_div dut(clk,rst,dividend,divisor,sign,opn_valid,res_valid,res_ready,result);
task tick;begin #2;clk=1;#1;clk=0;#1;end endtask
task clear_state;begin rst=1;tick;if(res_valid !== 1'b0)$fatal(1,"division reset");rst=0;end endtask
task operation(input integer av,input integer bv,input integer mode);
 integer ai,bi,q,r,count,hold;reg[15:0] expected;
 begin
  ai=(mode && av>=128)?av-256:av;bi=(mode && bv>=128)?bv-256:bv;
  if(bi==0)$fatal(1,"invalid generated divisor");
  q=ai/bi;r=ai%bi;expected={8'(r),8'(q)};
  dividend=av;divisor=bv;sign=mode;opn_valid=1;res_ready=0;tick;opn_valid=0;
  count=0;
  while(res_valid === 1'b0 && count<16)begin tick;count=count+1;end
  if(res_valid !== 1'b1)$fatal(1,"division ready timeout");
  if(result !== expected)$fatal(1,"division a=%0d b=%0d mode=%0d got=%h expected=%h",ai,bi,mode,result,expected);
  for(hold=0;hold<2;hold=hold+1)begin tick;
    if(res_valid !== 1'b1 || result !== expected)$fatal(1,"result not held under backpressure");end
  res_ready=1;tick;if(res_valid !== 1'b0)$fatal(1,"ready handshake");res_ready=0;
 end
endtask
initial begin
 clear_state;
 for(aa=0;aa<256;aa=aa+1)for(bb=1;bb<256;bb=bb+1)operation(aa,bb,0);
$display("VAI_RTL_GROUP __TOKEN__ all_unsigned_pairs_nonzero_divisor");
 for(aa=0;aa<256;aa=aa+1)for(bb=1;bb<256;bb=bb+1)
   if(!(aa==128 && bb==255))operation(aa,bb,1);
$display("VAI_RTL_GROUP __TOKEN__ all_signed_pairs_except_overflow");
 dividend=123;divisor=7;sign=0;opn_valid=1;tick;opn_valid=0;tick;clear_state;
 repeat(12)begin tick;if(res_valid !== 1'b0)$fatal(1,"reset did not abort request");end
 operation(255,7,0);operation(156,10,1);operation(100,246,1);
$display("VAI_RTL_GROUP __TOKEN__ backpressure_and_reset_abort");$display("VAI_RTL_DONE __TOKEN__"); $finish;
end
initial begin #1000000000; $fatal(1,"watchdog"); end
endmodule
