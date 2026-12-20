module fixed_point_subtractor #(parameter Q=15,N=32)(input[N-1:0]a,b,output reg[N-1:0]c);
reg signed[N+1:0]av,bv,t;reg[N:0]m;localparam[N-2:0]MAX={(N-1){1'b1}};
always@*begin av=$signed({2'b00,a[N-2:0]});bv=$signed({2'b00,b[N-2:0]});if(a[N-1])av=-av;if(b[N-1])bv=-bv;
t=av-bv;m=(t<0)?-t:t;if(m>MAX)m=MAX;if(m==0)c=0;else c={(t<0),m[N-2:0]};end endmodule