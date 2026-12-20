module alu(input[31:0]a,b,input[5:0]aluc,output reg[31:0]r,output zero,output reg carry,output negative,output reg overflow,flag);
reg[32:0]wide;assign zero=r==0;assign negative=r[31];always@*begin r=0;carry=0;overflow=0;flag=0;wide=0;
case(aluc)
32,33:begin wide={1'b0,a}+{1'b0,b};r=wide[31:0];carry=wide[32];if(aluc==32)overflow=(a[31]==b[31] && r[31]!=a[31]);end
34,35:begin r=a-b;carry=a>=b;if(aluc==34)overflow=(a[31]!=b[31] && r[31]!=a[31]);end
36:r=a&b;37:r=a|b;38:r=a^b;39:r=~(a|b);
42:begin r=($signed(a)<$signed(b));flag=r[0];end 43:begin r=(a<b);flag=r[0];end
0:r=b<<a;2:r=b>>a;3:r=$signed(b)>>>a;4:r=b<<a[4:0];6:r=b>>a[4:0];7:r=$signed(b)>>>a[4:0];15:r={a[15:0],16'b0};default:r=0;
endcase end endmodule