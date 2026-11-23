.. http:get:: /pets

   **List all pets**

   :queryparam limit:
      .. openapi-commonmark:: "How many items to return at one time (max 100)"

   :queryparamtype limit: integer:int32
   :resjsonarr id:
   :resjsonarrtype id: integer:int64, required
   :resjsonarr name:
   :resjsonarrtype name: string, required
   :resjsonarr tag:
   :resjsonarrtype tag: string

   :statuscode 200:
      .. openapi-commonmark:: "A paged array of pets"



   :resheader x-next:
      .. openapi-commonmark:: "A link to the next page of responses"

   :resheadertype x-next: string
   :response default:
      .. openapi-commonmark:: "unexpected error"


.. http:post:: /pets

   **Create a pet**

   :statuscode 201:
      .. openapi-commonmark:: "Null response"

   :response default:
      .. openapi-commonmark:: "unexpected error"


.. http:get:: /pets/{petId}

   **Info for a specific pet**

   :param petId:
      .. openapi-commonmark:: "The id of the pet to retrieve"

   :paramtype petId: string, required
   :resjsonarr id:
   :resjsonarrtype id: integer:int64, required
   :resjsonarr name:
   :resjsonarrtype name: string, required
   :resjsonarr tag:
   :resjsonarrtype tag: string

   :statuscode 200:
      .. openapi-commonmark:: "Expected response to a valid request"


   :response default:
      .. openapi-commonmark:: "unexpected error"
