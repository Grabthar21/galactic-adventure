#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SpacePieceGraphTools.generated.h"

class UBlueprint;

/**
 * Blueprint graph editing for editor Python (unreal.SpacePieceGraphTools).
 * GraphName "" means "EventGraph". Node names are the object names shown by ListNodes
 * (e.g. K2Node_CallFunction_Cb2Play1). Every change is one undo step (Ctrl+Z works).
 */
UCLASS()
class SPACEPIECETOOLS_API USpacePieceGraphTools : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Names of every graph in the Blueprint (event graphs, functions, macros). */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> ListGraphs(UBlueprint* Blueprint);

	/** One line per node: Name|Class|Title|X|Y|Width|Height|Comment */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> ListNodes(UBlueprint* Blueprint, const FString& GraphName);

	/** One line per pin: Name|In/Out|Category|SubCategoryObject|Default|DefaultObject|LinkedTo(Node.Pin;...) */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> ListPins(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName);

	/** Paste copied-node text (T3D) like Ctrl+V, top-left of the pasted set at (PosX, PosY).
	 *  Returns the new node names, or one line starting "ERROR:". */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> PasteNodes(UBlueprint* Blueprint, const FString& GraphName, const FString& Text, int32 PosX, int32 PosY);

	/** Delete nodes by name. Returns how many were deleted. */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static int32 DeleteNodes(UBlueprint* Blueprint, const FString& GraphName, const TArray<FString>& NodeNames);

	/** Delete each comment box whose text starts with CommentStartsWith, plus every node whose
	 *  top-left corner lies inside it. bDryRun: only report. Returns the names (to be) deleted. */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> DeleteCommentGroup(UBlueprint* Blueprint, const FString& GraphName, const FString& CommentStartsWith, bool bDryRun);

	/** Copy nodes as text, like Ctrl+C. Empty NodeNames = the whole graph. */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static FString ExportNodes(UBlueprint* Blueprint, const FString& GraphName, const TArray<FString>& NodeNames);

	/** Wire FromNode.FromPin to ToNode.ToPin (the schema decides if it's allowed). */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static bool ConnectPins(UBlueprint* Blueprint, const FString& GraphName, const FString& FromNode, const FString& FromPin,
		const FString& ToNode, const FString& ToPin);

	/** Remove every wire on one pin. */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static bool BreakPinLinks(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName, const FString& PinName);

	/** Set a pin's default. For object/class pins pass an asset path (/Game/...). */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static bool SetPinDefault(UBlueprint* Blueprint, const FString& GraphName, const FString& NodeName, const FString& PinName,
		const FString& Value);

	/** Compile and return "errors=N warnings=M" followed by Severity|Message lines. */
	UFUNCTION(BlueprintCallable, Category = "SpacePiece|Graph")
	static TArray<FString> CompileWithLog(UBlueprint* Blueprint);
};
