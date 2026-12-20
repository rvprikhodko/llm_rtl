"""Контроли замечаний независимого аудита; модельные клиенты не используются."""


def cla(ripple=False, renamed=False):
    lines = ['wire [15:0] propagate,generate_bit;',
             'wire [16:0] carry;',
             'assign propagate=left^right;assign generate_bit=left&right;assign carry[0]=carry_in;']
    for i in range(16):
        if ripple:
            expr = f'generate_bit[{i}] | (propagate[{i}] & carry[{i}])'
        else:
            terms = [f'generate_bit[{i}]']
            for j in range(i - 1, -1, -1):
                terms.append('(' + ' & '.join([f'propagate[{k}]' for k in range(i, j, -1)] + [f'generate_bit[{j}]']) + ')')
            terms.append('(' + ' & '.join([f'propagate[{k}]' for k in range(i, -1, -1)] + ['carry_in']) + ')')
            expr = ' | '.join(terms)
        lines.append(f'assign carry[{i+1}]={expr};assign result[{i}]=propagate[{i}]^carry[{i}];')
    code = '''module block16(input[15:0]left,right,input carry_in,output[15:0]result,output carry_out);
''' + '\n'.join(lines) + '''
assign carry_out=carry[16];endmodule
module adder_32bit(input[32:1]A,B,output[32:1]S,output C32);
wire middle;
block16 low(A[16:1],B[16:1],1'b0,S[16:1],middle);
block16 high(A[32:17],B[32:17],middle,S[32:17],C32);
endmodule'''
    if renamed:
        for old, new in [('block16','arbitrary_unit'), ('propagate','xx'), ('generate_bit','yy'), ('carry_in','zz'), ('carry_out','ww'), ('carry','links'), ('result','rr')]:
            code = code.replace(old, new)
    return code


def adder8_hierarchy():
    return '''module half(input[7:0]aa,bb,input cc,output[7:0]ss,output dd);
assign {dd,ss}={1'b0,aa}+{1'b0,bb}+cc;endmodule
module adder_16bit(input[15:0]a,b,input Cin,output[15:0]y,output Co);
wire carry;half first(a[7:0],b[7:0],Cin,y[7:0],carry);
half second(a[15:8],b[15:8],carry,y[15:8],Co);endmodule'''


def additions(root):
    from pathlib import Path
    root = Path(root)
    saved = root/'results/rtllm-qwen37-base-r02-v5-20261021-22/final/trials'
    def source(trial, filename):
        return (saved/trial/'candidate/rtl'/filename).read_text(encoding='utf-8')
    positive25 = '''module JC_counter(input clk,rst_n,output reg[63:0]Q);
always@(posedge clk or negedge rst_n)if(!rst_n)Q<=0;else Q<={~Q[0],Q[63:1]};endmodule'''
    positive30 = '''module LIFObuffer(input[3:0]dataIn,input RW,EN,Rst,Clk,output EMPTY,FULL,output reg[3:0]dataOut);
reg[3:0]mem[0:3];reg[2:0]count;integer i;assign EMPTY=count==0;assign FULL=count==4;
always@(posedge Clk)if(EN)begin if(Rst)begin count<=0;dataOut<=0;for(i=0;i<4;i=i+1)mem[i]<=0;end
else if(!RW && count<4)begin mem[count]<=dataIn;count<=count+1;end
else if(RW && count>0)begin dataOut<=mem[count-1];mem[count-1]<=0;count<=count-1;end end endmodule'''
    positive35 = '''module freq_divbyeven(input clk,rst_n,output reg clk_div);
parameter NUM_DIV=6;localparam W=($clog2(NUM_DIV/2)<1)?1:$clog2(NUM_DIV/2);reg[W-1:0]counter;
always@(posedge clk or negedge rst_n)if(!rst_n)begin counter<=0;clk_div<=0;end
else if(counter==NUM_DIV/2-1)begin counter<=0;clk_div<=~clk_div;end else counter<=counter+1;endmodule'''
    return [
        (8,'alternate',adder8_hierarchy()),
        (8,'negative_flat_word_adder',"module adder_16bit(input[15:0]a,b,input Cin,output[15:0]y,output Co);assign {Co,y}={1'b0,a}+{1'b0,b}+Cin;endmodule"),
        (9,'alternate',cla()),
        (9,'positive_renamed',cla(renamed=True)),
        (9,'negative_ripple',cla(ripple=True)),
        (9,'negative_recorded_ripple',source('RTLLM-GEN-009-r2-R02','adder_32bit.v')),
        (25,'alternate',positive25),
        (25,'mutant_synchronous_reset',positive25.replace('posedge clk or negedge rst_n','posedge clk')),
        (25,'negative_recorded_sync',source('RTLLM-GEN-025-r2-base','JC_counter.v')),
        (30,'alternate',positive30),
        (30,'mutant_reset_outside_enable',positive30.replace('always@(posedge Clk)if(EN)begin if(Rst)','always@(posedge Clk)begin if(Rst)').replace('else if(!RW && count<4)','else if(EN && !RW && count<4)').replace('else if(RW && count>0)','else if(EN && RW && count>0)')),
        (30,'negative_recorded_reset_priority',source('RTLLM-GEN-030-r3-base','LIFObuffer.v')),
        (35,'alternate',positive35),
        (35,'negative_zero_width',source('RTLLM-GEN-035-r1-base','freq_divbyeven.v')),
        (35,'mutant_wrong_numdiv2',positive35.replace('NUM_DIV/2-1','((NUM_DIV==2)?1:NUM_DIV/2-1)')),
    ]
