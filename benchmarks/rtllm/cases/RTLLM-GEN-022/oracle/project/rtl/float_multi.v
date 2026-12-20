module float_multi(input clk,rst,input[31:0]a,b,output reg[31:0]z);
function[63:0] rnd;input[47:0]p;input integer sh;reg[63:0]q;reg g,sticky;integer j;begin
q=0;g=0;sticky=0;if(sh<=0)q={16'b0,p}<<(-sh);else begin
if(sh<64)q={16'b0,p}>>sh;
if(sh<=48)g=p[sh-1];for(j=0;j<48;j=j+1)if(j<sh-1)sticky=sticky|p[j];
if(g && (sticky || q[0]))q=q+1;end rnd=q;end endfunction
function[31:0]mul;input[31:0]x,y;reg sign;reg[23:0]mx,my;reg[47:0]p;reg[63:0]q;integer power,lead,e,sh,j;begin
sign=x[31]^y[31];mx=0;my=0;p=0;q=0;power=0;lead=0;e=0;sh=0;mul={sign,31'b0};
if((x[30:23]==255 && x[22:0]!=0)||(y[30:23]==255 && y[22:0]!=0))mul=32'h7fc00000;
else if((x[30:23]==255 && y[30:0]==0)||(y[30:23]==255 && x[30:0]==0))mul=32'h7fc00000;
else if(x[30:23]==255 || y[30:23]==255)mul={sign,8'hff,23'b0};
else if(x[30:0]!=0 && y[30:0]!=0)begin
mx={x[30:23]!=0,x[22:0]};my={y[30:23]!=0,y[22:0]};p=mx*my;
power=(x[30:23]==0?-149:$signed({1'b0,x[30:23]})-150)+(y[30:23]==0?-149:$signed({1'b0,y[30:23]})-150);
for(j=0;j<48;j=j+1)if(p[j])lead=j;e=lead+power;
if(e>=-126)begin sh=lead-23;q=rnd(p,sh);if(q[24])begin q=q>>1;e=e+1;end
if(e>127)mul={sign,8'hff,23'b0};else begin mul={sign,8'b0,q[22:0]};mul[30:23]=e+127;end end
else begin q=rnd(p,-power-149);mul={sign,8'b0,q[22:0]};if(q[23])mul={sign,8'h01,23'b0};end end end endfunction
reg[2:0]phase;reg[31:0]pending;
always@(posedge clk or posedge rst)if(rst)begin phase<=0;pending<=0;z<=0;end else begin
phase<=phase+1;if(phase==0)pending<=mul(a,b);if(phase==7)z<=pending;end endmodule