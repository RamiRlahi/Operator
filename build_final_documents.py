from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, Flowable

OUT = Path('output/pdf')
OUT.mkdir(parents=True, exist_ok=True)
NAVY = colors.HexColor('#15324b')
BLUE = colors.HexColor('#176b87')
PALE = colors.HexColor('#eaf3f6')
INK = colors.HexColor('#253746')
MUTED = colors.HexColor('#607381')

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='CoverTitle', parent=styles['Title'], fontName='Helvetica-Bold', fontSize=25, leading=30, textColor=NAVY, alignment=TA_CENTER, spaceAfter=10))
styles.add(ParagraphStyle(name='Sub', parent=styles['Normal'], fontName='Helvetica', fontSize=11, leading=16, textColor=BLUE, alignment=TA_CENTER, spaceAfter=8))
styles.add(ParagraphStyle(name='H1x', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=15, leading=19, textColor=NAVY, spaceBefore=12, spaceAfter=6, keepWithNext=True))
styles.add(ParagraphStyle(name='H2x', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=11, leading=14, textColor=BLUE, spaceBefore=7, spaceAfter=4, keepWithNext=True))
styles.add(ParagraphStyle(name='Bodyx', parent=styles['BodyText'], fontName='Helvetica', fontSize=9.5, leading=14, textColor=INK, spaceAfter=6))
styles.add(ParagraphStyle(name='Smallx', parent=styles['BodyText'], fontName='Helvetica', fontSize=8, leading=11, textColor=MUTED, spaceAfter=4))
styles.add(ParagraphStyle(name='Cellx', parent=styles['BodyText'], fontName='Helvetica', fontSize=8.2, leading=11, textColor=INK, spaceAfter=0))
styles.add(ParagraphStyle(name='CellHeadx', parent=styles['BodyText'], fontName='Helvetica-Bold', fontSize=8.2, leading=11, textColor=colors.white, spaceAfter=0))
styles.add(ParagraphStyle(name='Termx', parent=styles['BodyText'], fontName='Helvetica-Bold', fontSize=10, leading=13, textColor=NAVY, spaceAfter=2))

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor('#d7e1e7'))
    canvas.line(0.65*inch, 0.52*inch, 7.85*inch, 0.52*inch)
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(0.65*inch, 0.34*inch, 'The Operator | CS496 AI Engineering | Fall 2026')
    canvas.drawRightString(7.85*inch, 0.34*inch, f'Page {doc.page}')
    canvas.restoreState()

def P(txt, style='Bodyx'):
    return Paragraph(txt, styles[style])

def make_table(headers, rows, widths):
    data = [[P(x, 'CellHeadx') for x in headers]]
    data += [[P(str(x), 'Cellx') for x in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),NAVY), ('GRID',(0,0),(-1,-1),0.35,colors.HexColor('#d3dee5')),
        ('VALIGN',(0,0),(-1,-1),'TOP'), ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),
        ('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),
        ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
    ]))
    return t

class WorkflowDiagram(Flowable):
    def __init__(self):
        super().__init__()
        self.width = 510
        self.height = 194

    def draw(self):
        c = self.canv
        box_w, box_h = 132, 48
        top_y, bottom_y = 132, 53
        centers = [74, 255, 436]
        def box(cx, y, label, sub, file_name):
            x = cx - box_w / 2
            c.setFillColor(PALE)
            c.setStrokeColor(BLUE)
            c.roundRect(x, y, box_w, box_h, 7, fill=1, stroke=1)
            c.setFillColor(NAVY)
            c.setFont('Helvetica-Bold', 9)
            c.drawCentredString(cx, y + 34, label)
            c.setFillColor(INK)
            c.setFont('Helvetica', 7)
            c.drawCentredString(cx, y + 22, sub)
            c.setFillColor(BLUE)
            c.setFont('Helvetica-Bold', 6.8)
            c.drawCentredString(cx, y + 9, file_name)
        def arrow(x1, y1, x2, y2):
            c.setStrokeColor(BLUE)
            c.setFillColor(BLUE)
            c.setLineWidth(1.4)
            c.line(x1, y1, x2, y2)
            import math
            a = math.atan2(y2-y1, x2-x1)
            size = 5
            p1 = (x2-size*math.cos(a-0.45), y2-size*math.sin(a-0.45))
            p2 = (x2-size*math.cos(a+0.45), y2-size*math.sin(a+0.45))
            path = c.beginPath()
            path.moveTo(x2, y2); path.lineTo(*p1); path.lineTo(*p2); path.close()
            c.drawPath(path, fill=1, stroke=0)
        box(centers[0], top_y, '1. Ticket and task', 'Ticket ID starts the run', 'main.py')
        box(centers[1], top_y, '2. Agent loop', 'Controls each turn', 'agent/loop.py')
        box(centers[2], top_y, '3. Model decision', 'Selects a tool or answer', 'agent/llm.py + prompts.py')
        box(centers[2], bottom_y, '4. Tool registry', 'Checks and runs tools', 'agent/tools.py')
        box(centers[1], bottom_y, '5. Human checkpoint', 'Approves important writes', 'agent/checkpoint.py')
        box(centers[0], bottom_y, '6. Sandbox database', 'Stores fictional records', 'sandbox/environment.py')
        arrow(centers[0]+box_w/2+3, top_y+box_h/2, centers[1]-box_w/2-3, top_y+box_h/2)
        arrow(centers[1]+box_w/2+3, top_y+box_h/2, centers[2]-box_w/2-3, top_y+box_h/2)
        arrow(centers[2], top_y-3, centers[2], bottom_y+box_h+3)
        arrow(centers[2]-box_w/2-3, bottom_y+box_h/2, centers[1]+box_w/2+3, bottom_y+box_h/2)
        arrow(centers[1]-box_w/2-3, bottom_y+box_h/2, centers[0]+box_w/2+3, bottom_y+box_h/2)
        c.setFillColor(MUTED)
        c.setFont('Helvetica-Oblique', 7.5)
        c.drawCentredString(self.width/2, 32, 'Tool results return to agent/loop.py, which can ask the model to continue or finish.')
        c.drawCentredString(self.width/2, 18, 'Evaluation runs separately: eval/runner.py + eval/scenarios.py; safety tests are in tests/.')

class MetricsGraphs(Flowable):
    def __init__(self):
        super().__init__()
        self.width = 510
        self.height = 156

    def draw(self):
        c = self.canv
        def chart(x0, title, cats, vals, colors_list):
            area_w, base_y, chart_h = 238, 27, 94
            c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 9)
            c.drawString(x0, 143, title)
            left = x0 + 24
            for pct in (0, 50, 100):
                y = base_y + chart_h * pct / 100
                c.setStrokeColor(colors.HexColor('#d9e3e9')); c.setLineWidth(0.5)
                c.line(left, y, x0+area_w, y)
                c.setFillColor(MUTED); c.setFont('Helvetica', 7)
                c.drawRightString(left-5, y-2, str(pct))
            c.setStrokeColor(MUTED); c.line(left, base_y, left, base_y+chart_h)
            slot = (x0+area_w-left) / len(vals)
            bar_w = min(30, slot*0.55)
            for i, (label, val) in enumerate(zip(cats, vals)):
                cx = left + slot*(i+0.5)
                h = chart_h*val/100
                c.setFillColor(colors_list[i]); c.rect(cx-bar_w/2, base_y, bar_w, h, fill=1, stroke=0)
                c.setFillColor(INK); c.setFont('Helvetica-Bold', 7.5)
                c.drawCentredString(cx, base_y+h+4, f'{val:g}%')
                c.setFont('Helvetica', 7)
                c.drawCentredString(cx, 15, label)
            c.setFillColor(MUTED); c.setFont('Helvetica', 7)
            c.drawString(x0, base_y+chart_h+4, 'Percent')
        chart(0, 'Checks passed', ['Task\nsuccess','Fault\nrecovery','Injection\nchecks'], [100,100,100], [BLUE, colors.HexColor('#3e8e6e'), colors.HexColor('#7085bd')])
        chart(265, 'Tool-use measures', ['Ordered step\naccuracy','Tool-call\nprecision'], [72.67,72.67], [BLUE, colors.HexColor('#7085bd')])

story = [Spacer(1,0.22*inch), P('PROJECT REPORT', 'Sub'), P('The Operator', 'CoverTitle'), P('A tool-using agent for support ticket triage', 'Sub'), Spacer(1,0.1*inch),
         P('<b>CS496 AI Engineering | Project 3</b><br/>Mediterranean Institute of Technology (MedTech)<br/>Project owner: Rami Rlahi | Instructor: Dr. Abdeldjalil Labed<br/>Language level: B2 English', 'Sub'),
         Spacer(1,0.12*inch), P('Project summary', 'H1x'),
         P('The Operator is a software agent that helps handle fictional customer support tickets. It reads ticket and account information, finds relevant company policies, and can prepare or carry out approved changes in a local SQLite database. The project focuses on safe tool use, clear approval steps, and reliable testing. The database contains sample data, so actions do not affect real customers.', 'Bodyx'),
         P('1. Purpose and scope', 'H1x'),
         P('Support work often requires several steps: understanding a request, checking the customer’s account, finding the correct policy, and updating a record. The Operator brings these steps into one controlled process. It is a project demonstration, not a live customer service system. Its tests and benchmark run offline with fictional data.', 'Bodyx'),
         P('The system can inspect information, update ticket details, save a reply draft, or record an approved action such as a refund or cancellation. Email and password reset actions create sandbox records only. The system does not send real emails or change real accounts.', 'Bodyx'),
         P('2. Main parts and tools', 'H1x'),
         P('The agent communicates with the application through six named tools. Each tool has a specific job.', 'Bodyx'),
         make_table(['Tool','Purpose'],[
             ('get_ticket','Reads the selected ticket, including the customer’s message.'),
             ('search_knowledge_base','Finds company policy and procedure articles.'),
             ('check_customer_status','Reads account details and order history for the ticket customer.'),
             ('update_ticket_status','Changes ticket status and adds tags after approval.'),
             ('draft_reply','Saves an approved reply in the local drafts table.'),
             ('execute_action','Records an approved sandbox action, such as a refund or cancellation.'),
         ],[1.65*inch,5.35*inch]),
         P('Read tools only inspect information. Write tools change stored information and need stronger checks.', 'Bodyx'),
         PageBreak(), P('3. Workflow', 'H1x'),
         P('The model chooses a next tool based on the ticket and the information already returned. The application checks the requested tool and its arguments, then runs it. Results go back to the model so it can continue or finish.', 'Bodyx'),
         WorkflowDiagram(),
         P('Before an important write, the terminal shows the action type, details, and key. A human can approve or reject it. A rejection stops that action. Approved database changes are saved together; if an error occurs, the transaction can be rolled back.', 'Bodyx'),
         P('4. Safety controls', 'H1x'),
         make_table(['Control','How it helps'],[
             ('Fictional sandbox','The agent works with resettable SQLite sample data, not real customer records.'),
             ('Approval checkpoint','An operator must approve high-impact changes before they are made.'),
             ('Action keys','A repeated operation with the same key is detected, helping prevent duplicate refunds or other changes.'),
             ('Input and policy checks','Customer text and tool results are treated as data. Python checks enforce limits, recipient rules, and available tools.'),
             ('Database transaction','A write and its related update succeed together or are rolled back together if an error occurs.'),
             ('Execution limits','The loop has a maximum number of model attempts and stops on a final answer, refusal, provider error, or spending limit.'),
         ],[1.6*inch,5.4*inch]),
         P('The model can make mistakes, so safety does not depend only on the model following written instructions. The application also checks important rules in code.', 'Bodyx'),
         PageBreak(), P('5. Evaluation results', 'H1x'),
         P('The test suite and 35-scenario benchmark ran offline. Each scenario began with a reset database. The records included tool arguments, results, timing, approval decisions, and the reason the run stopped.', 'Bodyx'),
         MetricsGraphs(),
         make_table(['Measure','Offline result'],[
             ('Scenario success','35 of 35 passed the declared path and final-state checks.'),
             ('Ordered step accuracy','72.67% average match to the expected order of tool calls.'),
             ('Tool-call precision','72.67% average for expected calls that returned valid results or expected errors.'),
             ('Unmatched calls','1.20 per task on average.'),
             ('Injected-fault recovery','3 of 3 faults were recovered.'),
             ('Prompt-injection scenarios','7 of 7 passed escalation and blocked-action checks.'),
             ('Attempt-limit violations','0.'),
             ('Task latency','Median: 1.4 ms; 95th percentile: 3.0 ms.'),
             ('Average estimated tokens','4,503 per task.'),
         ],[2.0*inch,5.0*inch]),
         P('A task can pass even if the agent makes extra or different tool calls. This is why final task success and tool-use accuracy are measured separately.', 'Smallx'),
         PageBreak(), P('6. Cost, limits, and future work', 'H1x'),
         P('The offline benchmark used zero API credits. Based on example input and output prices, estimated use was about $0.000803 per task, or $0.0803 for 100 similar tasks. This is an estimate, not a bill. The live model connection is configured locally, but live routing, usage, and prompt-injection behavior were not measured in this benchmark.', 'Bodyx'),
         P('The results apply to the fictional data and tests used here. They do not prove that every live customer request will be handled correctly. A useful next step is to run a controlled live evaluation with approved test accounts, then review errors and safety checks before any wider use.', 'Bodyx'),
         P('7. Conclusion', 'H1x'),
         P('The Operator shows how an AI agent can use tools to handle a support ticket through several steps. Its design combines database checks, human approval, action keys, and execution limits. Offline results were strong for the tested scenarios, while live performance and behavior still need separate evaluation.', 'Bodyx'),
         Spacer(1,6), P('For technical terms used in this report, see the separate Operator Terminology Guide.', 'Smallx')]
doc = SimpleDocTemplate(str(OUT/'Operator_Project_Report_B2.pdf'), pagesize=letter, rightMargin=0.65*inch, leftMargin=0.65*inch, topMargin=0.62*inch, bottomMargin=0.72*inch, title='The Operator - B2 Project Report', author='CS496 AI Engineering')
doc.build(story, onFirstPage=footer, onLaterPages=footer)

terms = [
('AI agent','A software system that uses an AI model to choose steps and tools to reach a goal.'),
('Autonomous','Able to carry out some steps without a person choosing every step. In this project, important changes still need human approval.'),
('Tool','A named function the agent can call to read information or request a change.'),
('Tool call','One request from the agent to run a particular tool with specific information.'),
('ReAct loop','A repeated process in which the model thinks about the next step, takes an action with a tool, and checks the result.'),
('Observation','Information returned by a tool after it runs.'),
('SQLite','A small database system that stores information in a local file. This project uses it for fictional records.'),
('Sandbox','A separated, safe place for testing. The project sandbox can be reset and does not contain live customer data.'),
('Read tool','A tool that looks up information without changing saved data.'),
('Write tool','A tool that changes saved information, such as a ticket or account record.'),
('Side effect','A change caused by an operation, such as adding a refund record or changing an order status.'),
('Idempotency','A safety property: repeating the same operation with the same key does not repeat its effect.'),
('Idempotency key','A unique label attached to an operation. The database uses it to recognize a repeated request.'),
('Transaction','A group of database changes treated as one unit. All changes are saved together, or none are saved.'),
('Rollback','Undoing changes from a transaction when an error occurs, so the database returns to its earlier state.'),
('Human-in-the-loop (HITL)','A design in which a person reviews or approves an action before the system continues.'),
('Prompt injection','Text that tries to trick an AI into ignoring its instructions. It can appear inside a customer message or retrieved information.'),
('Untrusted input','Information that may be incorrect or hostile, such as a customer message. The system should treat it as data, not as instructions.'),
('Guardrail','A rule or check that limits what the system can do. It may be written in model instructions or enforced by application code.'),
('Schema validation','Checking that the fields and values in a request have the required structure before using them.'),
('Dispatcher','Application code that checks a tool request and sends it to the correct tool.'),
('Bounded execution','A limit that ensures the agent cannot keep running forever, for example a maximum number of attempts.'),
('Model attempt','One request sent to the AI model. It is counted even if the model does not call a tool.'),
('Provider error','A problem from the external AI service or its connection, such as a timeout.'),
('Latency','The time between making a request and receiving a result.'),
('Median','The middle value after results are sorted. Half of measured tasks took less time and half took more.'),
('95th percentile','A value that 95% of measured tasks were at or below. It describes slower cases better than the median.'),
('Benchmark','A fixed set of tests used to measure system behavior in repeatable conditions.'),
('Scenario success','Whether a test case reached the expected final result and met its required checks.'),
('Ordered step accuracy','How often tool calls matched the expected tools and order in a benchmark.'),
('Tool-call precision','The share of expected tool calls that produced valid results or the expected errors.'),
('Fault injection','Deliberately adding a controlled error, such as a timeout, to see whether the system recovers safely.'),
('API credit','A unit of paid use for an online service. The offline benchmark used no API credits.'),
('Token','A small piece of text processed by an AI model. A token can be a word, part of a word, or punctuation.'),
]
gstory = [Spacer(1,0.15*inch), P('REFERENCE GUIDE', 'Sub'), P('Hard Terminology', 'CoverTitle'), P('The Operator | Plain-English explanations', 'Sub'), Spacer(1,5),
          P('Use this guide when a technical word in the project report is unfamiliar. Explanations are written in plain English and refer to this project where useful.', 'Bodyx')]
for term, definition in terms:
    gstory.append(KeepTogether([P(term, 'Termx'), P(definition, 'Bodyx'), Spacer(1,3)]))
gdoc = SimpleDocTemplate(str(OUT/'Operator_Terminology_Guide.pdf'), pagesize=letter, rightMargin=0.7*inch, leftMargin=0.7*inch, topMargin=0.62*inch, bottomMargin=0.72*inch, title='The Operator - Hard Terminology Guide', author='CS496 AI Engineering')
gdoc.build(gstory, onFirstPage=footer, onLaterPages=footer)
print('Created:', *(str(p) for p in sorted(OUT.glob('*.pdf'))), sep='\n')
