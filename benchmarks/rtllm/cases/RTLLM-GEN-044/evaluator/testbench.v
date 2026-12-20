`timescale 1ns/1ps
module vai_contract_tb;
reg[31:0]a=0,b=0;reg[5:0]op=0;wire[31:0]r;wire z,c,n,v,f;reg[31:0]er;reg ez,ec,en,ev,ef;reg[32:0]wide;reg signed[63:0]sa,sb,st;integer i,j;reg[31:0]rng=32'h444a9813;
alu dut(a,b,op,r,z,c,n,v,f);
task check;begin er=0;ec=0;ev=0;ef=0;wide=0;sa=$signed(a);sb=$signed(b);st=0;
case(op)
32,33:begin wide={1'b0,a}+{1'b0,b};er=wide;ec=wide[32];st=sa+sb;if(op==32)ev=(st>64'sh7fffffff || st< -64'sh80000000);end
34,35:begin er=a-b;ec=(a>=b);st=sa-sb;if(op==34)ev=(st>64'sh7fffffff || st< -64'sh80000000);end
36:er=a&b;37:er=a|b;38:er=a^b;39:er=~(a|b);
42:begin er=sa<sb;ef=er[0];end 43:begin er=a<b;ef=er[0];end
0:er=(a>=32)?0:b<<a;2:er=(a>=32)?0:b>>a;3:begin if(a>=32)er={32{b[31]}};else begin st=sb>>>a;er=st[31:0];end end
4:er=b<<a[4:0];6:er=b>>a[4:0];7:begin st=sb>>>a[4:0];er=st[31:0];end 15:er={a[15:0],16'b0};default:er=0;endcase
ez=(er==0);en=er[31];#1;if({r,z,c,n,v,f}!=={er,ez,ec,en,ev,ef})$fatal(1,"ALU op=%0d a=%h b=%h got=%h/%b%b%b%b%b expected=%h/%b%b%b%b%b",op,a,b,r,z,c,n,v,f,er,ez,ec,en,ev,ef);end endtask
task allops;begin for(j=0;j<64;j=j+1)begin op=j;check;end end endtask
initial begin a=1;b=2;#1;
a=32'h7fffffff;b=1;allops;a=32'h80000000;b=1;allops;a=32'hffffffff;b=1;allops;a=0;b=1;allops;a=32'h80000000;b=32'hffffffff;allops;
for(i=0;i<700;i=i+1)begin rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);a=(i<65)?i:rng;rng=rng^(rng<<13);rng=rng^(rng>>17);rng=rng^(rng<<5);b=rng;allops;end $display("VAI_CONTRACT_OK");$finish;end
initial begin #3000000;$fatal(1,"WATCHDOG");end
endmodule
