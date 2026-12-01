#include "SpacePieceGraphTools.h"

#include "EdGraph/EdGraph.h"
#include "EdGraph/EdGraphNode.h"
#include "EdGraph/EdGraphPin.h"
#include "EdGraph/EdGraphSchema.h"
#include "EdGraphNode_Comment.h"
#include "EdGraphUtilities.h"
#include "Engine/Blueprint.h"
#include "K2Node.h"
#include "K2Node_Event.h"
#include "Kismet2/BlueprintEditorUtils.h"
#include "Kismet2/CompilerResultsLog.h"
#include "Kismet2/KismetEditorUtilities.h"
#include "Logging/TokenizedMessage.h"
#include "ScopedTransaction.h"

#define LOCTEXT_NAMESPACE "SpacePieceGraphTools"

namespace SpacePieceGraph
{
	UEdGraph* FindGraph(UBlueprint* Blueprint, const FString& GraphName)
	{
		if (!Blueprint)
		{
			return nullptr;
		}
		const FString Want = GraphName.IsEmpty() ? FString(TEXT("EventGraph")) : GraphName;
		TArray<UEdGraph*> Graphs;
		Blueprint->GetAllGraphs(Graphs);
		for (UEdGraph* Graph : Graphs)
		{
			if (Graph && Graph->GetName() == Want)
			{
				return Graph;
			}
		}
		return nullptr;
	}

	UEdGraphNode* FindNode(UEdGraph* Graph, const FString& NodeName)
	{
		if (!Graph)
		{
			return nullptr;
		}
		for (UEdGraphNode* Node : Graph->Nodes)
		{
			if (Node && Node->GetName() == NodeName)
			{
				return Node;
			}
		}
		return nullptr;
	}

	UEdGraphPin* FindPin(UEdGraphNode* Node, const FString& PinName)
	{
		if (!Node)
		{
			return nullptr;
		}
		for (UEdGraphPin* Pin : Node->Pins)
		{
			if (Pin && Pin->PinName.ToString() == PinName)
			{
				return Pin;
			}
		}
		return nullptr;
	}

	FString OneLine(const FString& In)
	{
		FString Out = In;
		Out.ReplaceInline(TEXT("\r"), TEXT(" "));
		Out.ReplaceInline(TEXT("\n"), TEXT(" "));
		Out.ReplaceInline(TEXT("|"), TEXT("/"));
		return Out;
	}

	void MarkChanged(UBlueprint* Blueprint, UEdGraph* Graph, bool bStructural)
	{
		if (Graph)
		{
			Graph->NotifyGraphChanged();
		}
		if (bStructural)
		{
			FBlueprintEditorUtils::MarkBlueprintAsStructurallyModified(Blueprint);
		}
		else
		{
			FBlueprintEditorUtils::MarkBlueprintAsModified(Blueprint);
		}
	}
}

using namespace SpacePieceGraph;

TArray<FString> USpacePieceGraphTools::ListGraphs(UBlueprint* Blueprint)
{
	TArray<FString> Out;
	if (!Blueprint)
	{
		return Out;
	}
	TArray<UEdGraph*> Graphs;
	Blueprint->GetAllGraphs(Graphs);
	for (UEdGraph* Graph : Graphs)
	{
		if (Graph)
		{
			Out.Add(FString::Printf(TEXT("%s|%d nodes"), *Graph->GetName(), Graph->Nodes.Num()));
		}
	}
	return Out;
}

TArray<FString> USpacePieceGraphTools::ListNodes(UBlueprint* Blueprint, const FString& GraphName)
{
	TArray<FString> Out;
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	if (!Graph)
	{
		Out.Add(TEXT("ERROR: graph not found"));
		return Out;
	}
	for (UEdGraphNode* Node : Graph->Nodes)
	{
		if (!Node)
		{
			continue;
		}
		Out.Add(FString::Printf(TEXT("%s|%s|%s|%d|%d|%d|%d|%s"),
			*Node->GetName(),
			*Node->GetClass()->GetName(),
			*OneLine(Node->GetNodeTitle(ENodeTitleType::ListView).ToString()),
			Node->NodePosX, Node->NodePosY, Node->NodeWidth, Node->NodeHeight,
			*OneLine(Node->NodeComment)));
	}
	return Out;
}

TArray<FString> USpacePieceGraphTools::ListPins(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName)
{
	TArray<FString> Out;
	UEdGraphNode* Node = FindNode(FindGraph(Blueprint, GraphName), NodeName);
	if (!Node)
	{
		Out.Add(TEXT("ERROR: node not found"));
		return Out;
	}
	for (UEdGraphPin* Pin : Node->Pins)
	{
		if (!Pin)
		{
			continue;
		}
		TArray<FString> Links;
		for (UEdGraphPin* Other : Pin->LinkedTo)
		{
			if (Other && Other->GetOwningNodeUnchecked())
			{
				Links.Add(FString::Printf(TEXT("%s.%s"), *Other->GetOwningNode()->GetName(), *Other->PinName.ToString()));
			}
		}
		const UObject* SubObj = Pin->PinType.PinSubCategoryObject.Get();
		Out.Add(FString::Printf(TEXT("%s|%s|%s|%s|%s|%s|%s"),
			*Pin->PinName.ToString(),
			Pin->Direction == EGPD_Input ? TEXT("In") : TEXT("Out"),
			*Pin->PinType.PinCategory.ToString(),
			SubObj ? *SubObj->GetName() : TEXT(""),
			*OneLine(Pin->DefaultValue),
			Pin->DefaultObject ? *Pin->DefaultObject->GetPathName() : TEXT(""),
			*FString::Join(Links, TEXT(";"))));
	}
	return Out;
}

TArray<FString> USpacePieceGraphTools::PasteNodes(UBlueprint* Blueprint, const FString& GraphName, const FString& Text, int32 PosX, int32 PosY)
{
	TArray<FString> Out;
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	if (!Graph)
	{
		Out.Add(TEXT("ERROR: graph not found"));
		return Out;
	}
	if (!FEdGraphUtilities::CanImportNodesFromText(Graph, Text))
	{
		Out.Add(TEXT("ERROR: this text can't be pasted into this graph"));
		return Out;
	}

	bool bStructural = false;
	{
		const FScopedTransaction Transaction(LOCTEXT("Paste", "Paste Nodes (Space Piece)"));
		Graph->Modify();

		TSet<UEdGraphNode*> Pasted;
		FEdGraphUtilities::ImportNodesFromText(Graph, Text, Pasted);
		if (Pasted.Num() == 0)
		{
			Out.Add(TEXT("ERROR: nothing was pasted"));
			return Out;
		}

		int32 MinX = TNumericLimits<int32>::Max();
		int32 MinY = TNumericLimits<int32>::Max();
		for (UEdGraphNode* Node : Pasted)
		{
			MinX = FMath::Min(MinX, Node->NodePosX);
			MinY = FMath::Min(MinY, Node->NodePosY);
		}

		TArray<UK2Node_Event*> ExistingEvents;
		FBlueprintEditorUtils::GetAllNodesOfClass<UK2Node_Event>(Blueprint, ExistingEvents);

		for (UEdGraphNode* Node : Pasted)
		{
			Node->NodePosX = Node->NodePosX - MinX + PosX;
			Node->NodePosY = Node->NodePosY - MinY + PosY;
			Node->SnapToGrid(16);
			Node->CreateNewGuid();

			if (const UK2Node* K2 = Cast<UK2Node>(Node))
			{
				bStructural |= K2->NodeCausesStructuralBlueprintChange();
			}
			// Same as the editor's paste: a pasted event replaces a disabled "ghost" copy of itself.
			if (UK2Node_Event* Event = Cast<UK2Node_Event>(Node))
			{
				for (UK2Node_Event* Existing : ExistingEvents)
				{
					if (Existing && Existing != Event && Existing->bOverrideFunction &&
						UK2Node_Event::AreEventNodesIdentical(Event, Existing) && Existing->IsAutomaticallyPlacedGhostNode())
					{
						Existing->DestroyNode();
					}
				}
			}
			Out.Add(Node->GetName());
		}
	}
	MarkChanged(Blueprint, Graph, bStructural);
	return Out;
}

int32 USpacePieceGraphTools::DeleteNodes(UBlueprint* Blueprint, const FString& GraphName, const TArray<FString>& NodeNames)
{
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	if (!Graph)
	{
		return 0;
	}
	TArray<UEdGraphNode*> ToDelete;
	for (const FString& Name : NodeNames)
	{
		if (UEdGraphNode* Node = FindNode(Graph, Name))
		{
			ToDelete.AddUnique(Node);
		}
	}
	if (ToDelete.Num() == 0)
	{
		return 0;
	}
	{
		const FScopedTransaction Transaction(LOCTEXT("Delete", "Delete Nodes (Space Piece)"));
		Graph->Modify();
		for (UEdGraphNode* Node : ToDelete)
		{
			Node->Modify();
			FBlueprintEditorUtils::RemoveNode(Blueprint, Node, true);
		}
	}
	MarkChanged(Blueprint, Graph, true);
	return ToDelete.Num();
}

TArray<FString> USpacePieceGraphTools::DeleteCommentGroup(UBlueprint* Blueprint, const FString& GraphName, const FString& CommentStartsWith, bool bDryRun)
{
	TArray<FString> Names;
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	if (!Graph || CommentStartsWith.IsEmpty())
	{
		return Names;
	}
	TArray<UEdGraphNode*> ToDelete;
	for (UEdGraphNode* Node : Graph->Nodes)
	{
		UEdGraphNode_Comment* Comment = Cast<UEdGraphNode_Comment>(Node);
		if (!Comment || !Comment->NodeComment.StartsWith(CommentStartsWith))
		{
			continue;
		}
		const int32 X0 = Comment->NodePosX, Y0 = Comment->NodePosY;
		const int32 X1 = X0 + Comment->NodeWidth, Y1 = Y0 + Comment->NodeHeight;
		ToDelete.AddUnique(Comment);
		for (UEdGraphNode* Other : Graph->Nodes)
		{
			if (Other && Other != Comment && !Other->IsA<UEdGraphNode_Comment>() &&
				Other->NodePosX >= X0 && Other->NodePosX <= X1 && Other->NodePosY >= Y0 && Other->NodePosY <= Y1)
			{
				ToDelete.AddUnique(Other);
			}
		}
	}
	for (UEdGraphNode* Node : ToDelete)
	{
		Names.Add(Node->GetName());
	}
	if (bDryRun || ToDelete.Num() == 0)
	{
		return Names;
	}
	{
		const FScopedTransaction Transaction(LOCTEXT("DeleteGroup", "Delete Comment Group (Space Piece)"));
		Graph->Modify();
		for (UEdGraphNode* Node : ToDelete)
		{
			Node->Modify();
			FBlueprintEditorUtils::RemoveNode(Blueprint, Node, true);
		}
	}
	MarkChanged(Blueprint, Graph, true);
	return Names;
}

FString USpacePieceGraphTools::ExportNodes(UBlueprint* Blueprint, const FString& GraphName, const TArray<FString>& NodeNames)
{
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	if (!Graph)
	{
		return FString();
	}
	TSet<UObject*> ToExport;
	for (UEdGraphNode* Node : Graph->Nodes)
	{
		if (Node && (NodeNames.Num() == 0 || NodeNames.Contains(Node->GetName())) && Node->CanDuplicateNode())
		{
			Node->PrepareForCopying();
			ToExport.Add(Node);
		}
	}
	FString Text;
	FEdGraphUtilities::ExportNodesToText(ToExport, Text);
	for (UObject* Obj : ToExport)
	{
		CastChecked<UEdGraphNode>(Obj)->PostCopyNode();
	}
	return Text;
}

bool USpacePieceGraphTools::ConnectPins(UBlueprint* Blueprint, const FString& GraphName, const FString& FromNode, const FString& FromPin,
	const FString& ToNode, const FString& ToPin)
{
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	UEdGraphPin* A = FindPin(FindNode(Graph, FromNode), FromPin);
	UEdGraphPin* B = FindPin(FindNode(Graph, ToNode), ToPin);
	if (!A || !B)
	{
		return false;
	}
	bool bOk = false;
	{
		const FScopedTransaction Transaction(LOCTEXT("Connect", "Connect Pins (Space Piece)"));
		Graph->Modify();
		A->GetOwningNode()->Modify();
		B->GetOwningNode()->Modify();
		bOk = Graph->GetSchema()->TryCreateConnection(A, B);
	}
	MarkChanged(Blueprint, Graph, false);
	return bOk;
}

bool USpacePieceGraphTools::BreakPinLinks(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName, const FString& PinName)
{
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	UEdGraphPin* Pin = FindPin(FindNode(Graph, NodeName), PinName);
	if (!Pin)
	{
		return false;
	}
	{
		const FScopedTransaction Transaction(LOCTEXT("Break", "Break Pin Links (Space Piece)"));
		Graph->Modify();
		Pin->GetOwningNode()->Modify();
		Graph->GetSchema()->BreakPinLinks(*Pin, true);
	}
	MarkChanged(Blueprint, Graph, false);
	return true;
}

bool USpacePieceGraphTools::SetPinDefault(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName, const FString& PinName,
	const FString& Value)
{
	UEdGraph* Graph = FindGraph(Blueprint, GraphName);
	UEdGraphPin* Pin = FindPin(FindNode(Graph, NodeName), PinName);
	if (!Pin)
	{
		return false;
	}
	const FName Category = Pin->PinType.PinCategory;
	const bool bObjectPin = Category == TEXT("object") || Category == TEXT("class") || Category == TEXT("softobject") ||
		Category == TEXT("softclass") || Category == TEXT("interface");
	{
		const FScopedTransaction Transaction(LOCTEXT("SetDefault", "Set Pin Default (Space Piece)"));
		Pin->GetOwningNode()->Modify();
		if (bObjectPin)
		{
			UObject* Obj = Value.IsEmpty() ? nullptr : StaticLoadObject(UObject::StaticClass(), nullptr, *Value);
			if (!Value.IsEmpty() && !Obj)
			{
				return false;
			}
			Graph->GetSchema()->TrySetDefaultObject(*Pin, Obj);
		}
		else
		{
			Graph->GetSchema()->TrySetDefaultValue(*Pin, Value);
		}
	}
	MarkChanged(Blueprint, Graph, false);
	return true;
}

TArray<FString> USpacePieceGraphTools::CompileWithLog(UBlueprint* Blueprint)
{
	TArray<FString> Out;
	if (!Blueprint)
	{
		Out.Add(TEXT("ERROR: no blueprint"));
		return Out;
	}
	FCompilerResultsLog Log;
	FKismetEditorUtilities::CompileBlueprint(Blueprint, EBlueprintCompileOptions::None, &Log);
	Out.Add(FString::Printf(TEXT("errors=%d warnings=%d"), Log.NumErrors, Log.NumWarnings));
	for (const TSharedRef<FTokenizedMessage>& Message : Log.Messages)
	{
		const TCHAR* Severity = TEXT("Info");
		switch (Message->GetSeverity())
		{
		case EMessageSeverity::Error: Severity = TEXT("Error"); break;
		case EMessageSeverity::PerformanceWarning:
		case EMessageSeverity::Warning: Severity = TEXT("Warning"); break;
		default: break;
		}
		Out.Add(FString::Printf(TEXT("%s|%s"), Severity, *OneLine(Message->ToText().ToString())));
	}
	return Out;
}

#undef LOCTEXT_NAMESPACE
